#!/usr/bin/env python3
"""_ado_lib.py — shared helpers for azure-devops scripts.

Purpose: Centralize environment checks, authenticated Azure DevOps HTTP calls,
secret redaction, and structured BLOCKER/ERROR output for all azure-devops scripts.
Inputs: Imported by sibling scripts; reads AZURE_DEVOPS_PAT from the environment by name only.
Outputs: Structured BLOCKER/ERROR text on stderr with exit code 1 on failure.
Side effects: None by itself; http_request performs network I/O when called.

Requires Python 3.9+, standard library only. Not meant to be run directly.
"""

from __future__ import annotations

import base64
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_VERSION = "7.1"
MAX_RETRIES = 5
RETRY_DELAY_SECONDS = 2
RETRY_MAX_SECONDS = 60
REQUEST_TIMEOUT_SECONDS = 30
MAX_PR_DESCRIPTION = 4000

_BEARER_PATTERN = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+")
# "token", "JWT", "OAuth2.0", "TokenHandler", "authentication/authorization", also a Markdown underline
_WORD = r"(?:[Oo][Aa]uth2(?:\.0)?|[A-Z]{0,32}[a-z]{0,32}(?:[A-Z][a-z]{2,32}){0,4})"
_PLAIN_WORDS = re.compile(rf"{_WORD}(?:[-/_]{_WORD})*\.*|=+")
_TOKEN_PATTERN = re.compile(
    r"\b(?:ghp_[A-Za-z0-9]+|github_pat_[A-Za-z0-9_]+|"
    r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|"
    r"[A-Za-z0-9]{52}|[A-Za-z0-9]{75}AZDO[A-Za-z0-9]{5})\b"
)

def _current_secret_patterns() -> list[str]:
    pat = os.environ.get("AZURE_DEVOPS_PAT", "")
    return [pat] if pat else []

class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent urllib from forwarding the PAT Authorization header on redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_HTTP_OPENER = urllib.request.build_opener(_NoRedirectHandler())



# Copied links can carry a user name, as clone URLs do, a trailing slash, a query or a fragment.
# A user name with a password doesn't match, so a credential never gets further than this.
_PR_URL_PATTERN = re.compile(
    r"https://(?:[^/@:?#\s]+@)?(?:dev\.azure\.com/(?P<org>[^/]+)|(?P<legacy>[a-z0-9][a-z0-9-]*)\.visualstudio\.com(?:/DefaultCollection)?)"
    r"/(?:(?P<project>[^/]+)/)?_git/(?P<repo>[^/]+)/pullrequest/(?P<id>[0-9]+)/?(?:\?[^#\n]*)?(?:#.*)?",
    re.IGNORECASE,
)
PR_URL_HINT = "https://dev.azure.com/<org>/[<project>/]_git/<repo>/pullrequest/<id>"


def emit_blocker(code: str, required_input: list[str], next_question: str) -> None:
    """Emit the structured BLOCKER shape on stderr and exit 1."""
    print("BLOCKER:", file=sys.stderr)
    print(f"code: {code}", file=sys.stderr)
    print("required_input:", file=sys.stderr)
    for item in required_input:
        print(f"- {item}", file=sys.stderr)
    print(f"next_question: {next_question}", file=sys.stderr)
    sys.exit(1)


def emit_error(code: str, stage: str, message: str, recovery: str) -> None:
    """Emit the structured ERROR shape on stderr and exit 1."""
    print("ERROR:", file=sys.stderr)
    print(f"code: {code}", file=sys.stderr)
    print(f"stage: {stage}", file=sys.stderr)
    print(f"message: {message}", file=sys.stderr)
    print(f"recovery: {recovery}", file=sys.stderr)
    sys.exit(1)


def require_pat() -> str:
    """Return the PAT from the environment, or BLOCKER-exit when missing.

    The secret is only ever referenced by its environment variable name.
    """
    pat = os.environ.get("AZURE_DEVOPS_PAT", "")
    if not pat.strip():
        emit_blocker(
            "MISSING_AUTH",
            ["AZURE_DEVOPS_PAT"],
            "Provide an Azure DevOps PAT through AZURE_DEVOPS_PAT and retry.",
        )
    return pat

def quote_segment(value: str, *, name: str) -> str:
    """Validate and percent-encode one Azure DevOps URL path segment."""
    text = value if isinstance(value, str) else ""
    forbidden = set("/\\?#%")
    invalid = (
        not text.strip()
        or len(text) > 256
        or text in (".", "..")
        or any(ord(ch) < 32 or ord(ch) == 127 or ch in forbidden for ch in text)
    )
    if invalid:
        emit_blocker(
            "MISSING_INPUT",
            [f"valid {name}"],
            f"Provide a valid Azure DevOps {name} (no slashes, query characters, percent signs, or control characters).",
        )
    return urllib.parse.quote(text, safe="")


def redact_text(text: str | None) -> str | None:
    """Redact bearer tokens, supported PAT forms, and the current PAT recursively."""
    if text is None:
        return None
    for secret in _current_secret_patterns():
        text = text.replace(secret, "[REDACTED]")
    text = _BEARER_PATTERN.sub(r"\1[REDACTED]", text)
    return _TOKEN_PATTERN.sub("[REDACTED]", text)

def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {key: redact_value(item) for key, item in value.items()}
    return value


def normalize_repo_root_path(path: str | None) -> str | None:
    """Normalize a repo-root-relative path; None/empty/traversal → None.

    Only explicit "." / ".." segments are rejected; dotted filenames stay valid.
    """
    if path is None or path == "":
        return None
    segments = [s for s in path.lstrip("/").split("/") if s]
    if any(s in (".", "..") for s in segments):
        return None
    if not segments:
        return None
    return "/" + "/".join(segments)


def holds_credential(text: str) -> bool:
    """Tell a credential from text that only mentions one, such as "uses a Bearer token".

    A value after "Bearer" passes if it is shorter than six characters or consists of plain words.
    A secret made of letters only can look like a word and passes too.
    """
    values = (match.group(0)[len(match.group(1)):] for match in _BEARER_PATTERN.finditer(text))
    return (any(secret in text for secret in _current_secret_patterns()) or bool(_TOKEN_PATTERN.search(text))
            or any(len(value) >= 6 and not _PLAIN_WORDS.fullmatch(value) for value in values))


def refuse_credential(text: str, name: str) -> None:
    """Stop before a preview or write that would show or send a credential."""
    if holds_credential(text):
        emit_error("PARSE_FAILED", "parse", f"The {name} seems to contain a credential. It was neither shown nor sent.",
                   "Remove the credential from the text and revoke it if it is real.")


def outgoing_text(text: str, file: str | None, name: str) -> str:
    """Return text to publish from an argument or a UTF-8 file, without credentials.

    name is the option without dashes, such as "description" for --description and --description-file.
    """
    if file is not None:
        if text:
            emit_error("PARSE_FAILED", "parse", f"--{name} and --{name}-file can't be combined.", f"Use only --{name}-file.")
        try:
            with open(file, encoding="utf-8-sig") as handle:
                text = handle.read().rstrip("\n")
        except (OSError, UnicodeError):
            emit_error("PARSE_FAILED", "parse", f"The {name} file can't be read as UTF-8.", f"Check --{name}-file.")
    refuse_credential(text, name)
    return text


def pr_description(text: str, file: str | None) -> str:
    """Return the PR text from a UTF-8 file or an argument, within the Azure DevOps limit."""
    text = outgoing_text(text, file, "description")
    # Azure DevOps counts UTF-16 code units, as .NET does.
    length = len(text.encode("utf-16-le")) // 2
    if length > MAX_PR_DESCRIPTION:
        emit_error("PARSE_FAILED", "parse", f"The description has {length} characters. Azure DevOps allows {MAX_PR_DESCRIPTION}.",
                   "Shorten the description, then preview it again.")
    return text


def parse_pull_request_url(url: str) -> dict[str, Any] | None:
    """Parse an ADO PR URL into identifiers; None when the URL does not match."""
    match = _PR_URL_PATTERN.fullmatch(url)
    if not match:
        return None
    try:
        organization = match["org"] or match["legacy"]
        project, repository_id = match["project"], match["repo"]
        organization, project, repository_id = (
            urllib.parse.unquote(part, errors="strict")
            for part in (organization, project or repository_id, repository_id)
        )
        pull_request_id = int(match["id"])
    except ValueError:
        return None
    if not 0 < pull_request_id <= 2147483647:
        return None
    for name, value in (("organization", organization), ("project", project), ("repository_id", repository_id)):
        quote_segment(value, name=name)
    return {
        "organization": organization,
        "project": project,
        "repository_id": repository_id,
        "pull_request_id": pull_request_id,
    }


def fork_source(pull: dict[str, Any]) -> dict[str, Any] | None:
    """Name the source repository of a PR from a fork; None for a PR within one repository."""
    fork = pull.get("forkSource")
    if not isinstance(fork, dict) or not fork:
        return None
    source = fork.get("repository") if isinstance(fork.get("repository"), dict) else {}
    return {"repository_id": source.get("id"), "repository_name": source.get("name")}


def positive_id(value: str, name: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,9}", value or "") or int(value) > 2147483647:
        emit_error("PARSE_FAILED", "parse", f"Invalid {name}.", "Provide a positive integer.")
    return int(value)


def pull_request_target(args: Any) -> dict[str, Any]:
    """Return the PR named by --pull-request-url, or by the four identifier flags with environment fallbacks."""
    flags = {"organization": "ADO_ORGANIZATION", "project": "ADO_PROJECT",
             "repository_id": "ADO_REPOSITORY_ID", "pull_request_id": "ADO_PULL_REQUEST_ID"}
    if args.pull_request_url is not None:
        target = parse_pull_request_url(args.pull_request_url)
        if target is None or any(getattr(args, key) for key in flags):
            emit_error("PARSE_FAILED", "parse", "Expected one valid PR URL without other target flags.", f"Use {PR_URL_HINT}")
        return target
    target = {key: getattr(args, key) or os.environ.get(env, "") for key, env in flags.items()}
    missing = [key for key, value in target.items() if not value.strip()]
    if missing:
        emit_blocker("MISSING_INPUT", missing, "Provide the PR URL or its complete identifiers.")
    target["pull_request_id"] = positive_id(target["pull_request_id"], "pull request id")
    return target


def validate_ado_url(url: str, *, stage: str) -> None:
    """Reject authenticated requests to hosts outside Azure DevOps.

    vssps.dev.azure.com is the official Azure DevOps identity API host used by
    resolve-ado-user.py and is intentionally included in this narrow allowlist.
    """
    try:
        parsed = urllib.parse.urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        parsed = None
        hostname = None
        port = None
    allowed_host = hostname in ("dev.azure.com", "vssps.dev.azure.com") or (
        hostname is not None and hostname.endswith(".visualstudio.com")
    )
    if parsed is None or parsed.scheme != "https" or not allowed_host or port not in (None, 443):
        emit_error(
            "INVALID_URL",
            stage,
            "Refusing authenticated request: URL must use HTTPS with host dev.azure.com, vssps.dev.azure.com, or *.visualstudio.com.",
            "Provide an Azure DevOps HTTPS URL and retry.",
        )



class AdoRequestError(Exception):
    """Opt-in structured failure; legacy callers retain diagnostic-and-exit behavior."""

    def __init__(self, code: str, stage: str, message: str, *, outcome: str = "unknown", http_status: int | None = None):
        super().__init__(redact_text(message))
        self.code = code
        self.stage = stage
        self.outcome = outcome
        self.http_status = http_status


def _server_message(error: urllib.error.HTTPError) -> str:
    """Return the server's own explanation on one short, redacted line."""
    try:
        message = json.loads(error.read(20000).decode("utf-8", errors="replace"))["message"]
    except (AttributeError, KeyError, TypeError, ValueError, OSError, http.client.HTTPException):
        return "The server gave no readable reason."
    return (redact_text(" ".join(str(message).split())) or "")[:500]


def http_request(
    method: str,
    url: str,
    *,
    content_type: str | None = None,
    body: bytes | None = None,
    label: str,
    stage: str,
    error_code: str,
    error_message: str,
    error_recovery: str,
    raise_errors: bool = False,
) -> bytes:
    """Execute an authenticated ADO HTTP request.

    GET requests have bounded retries. Writes are attempted once: a timeout or
    server failure is reported as an unknown outcome and never replayed.
    """
    validate_ado_url(url, stage=stage)
    pat = require_pat()
    auth_header = base64.b64encode(f":{pat}".encode("utf-8")).decode("ascii")
    headers = {
        "Accept": "application/json",
        "Authorization": f"Basic {auth_header}",
    }
    if content_type is not None:
        headers["Content-Type"] = content_type

    started = time.monotonic()
    attempt = 0
    while True:
        attempt += 1
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with _HTTP_OPENER.open(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            retryable = exc.code >= 500 or exc.code in (408, 429)
            if raise_errors and (method != "GET" or not retryable):
                rejected = 400 <= exc.code < 500 and not retryable
                raise AdoRequestError(
                    "MISSING_AUTH" if exc.code in (401, 403) else error_code, stage,
                    f"Azure DevOps rejected {label} (HTTP {exc.code}). {_server_message(exc)}" if rejected and method != "GET" else error_message,
                    outcome="rejected" if rejected else "unknown", http_status=exc.code,
                ) from None
            if exc.code in (401, 403):
                reason = "" if method == "GET" else f"Azure DevOps rejected {label} (HTTP {exc.code}). {_server_message(exc)} Nothing was written. "
                emit_blocker(
                    "MISSING_AUTH",
                    ["AZURE_DEVOPS_PAT permissions"],
                    reason + "Provide a PAT with the required Azure DevOps scope and retry.",
                )
            if method != "GET" and 400 <= exc.code < 500 and not retryable:
                emit_error(
                    error_code,
                    stage,
                    f"Azure DevOps rejected {label} (HTTP {exc.code}). {_server_message(exc)}",
                    "Nothing was written. Correct the request before sending it again.",
                )
            if exc.code < 500 and exc.code not in (408, 429):
                emit_error(error_code, stage, error_message, error_recovery)
            if method != "GET":
                emit_error(
                    error_code,
                    stage,
                    f"{error_message} Outcome is unknown; the request may have been accepted.",
                    "Check Azure DevOps for the resulting artifact before retrying manually.",
                )
            last_error: BaseException = exc
        except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            if method != "GET":
                if raise_errors:
                    raise AdoRequestError(error_code, stage, error_message) from None
                emit_error(
                    error_code,
                    stage,
                    f"{error_message} Outcome is unknown; the request may have been accepted.",
                    "Check Azure DevOps for the resulting artifact before retrying manually.",
                )
            last_error = exc
        except http.client.HTTPException as exc:
            if not raise_errors:
                raise
            if method != "GET":
                raise AdoRequestError(error_code, stage, error_message) from None
            last_error = exc

        if method != "GET":
            emit_error(
                error_code,
                stage,
                f"{error_message} Outcome is unknown; the request may have been accepted.",
                "Check Azure DevOps for the resulting artifact before retrying manually.",
            )
        if attempt > MAX_RETRIES or (time.monotonic() - started) > RETRY_MAX_SECONDS:
            if raise_errors:
                raise AdoRequestError(error_code, stage, error_message,
                                      http_status=last_error.code if isinstance(last_error, urllib.error.HTTPError) else None) from None
            emit_error(error_code, stage, error_message, error_recovery)
        time.sleep(RETRY_DELAY_SECONDS)


def http_get_json(url: str, *, label: str, error_code: str, error_message: str, error_recovery: str, raise_errors: bool = False) -> Any:
    """GET a JSON document from the ADO API."""
    raw = http_request(
        "GET",
        url,
        label=label,
        stage="fetch",
        error_code=error_code,
        error_message=error_message,
        error_recovery=error_recovery,
        raise_errors=raise_errors,
    )
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        if raise_errors:
            raise AdoRequestError("PARSE_FAILED", "parse", f"Failed to parse the {label} response as JSON.") from None
        emit_error(
            "PARSE_FAILED",
            "parse",
            f"Failed to parse the {label} response as JSON.",
            "Check that the URL points at the Azure DevOps REST API and retry.",
        )


def http_write_json(
    method: str,
    content_type: str,
    url: str,
    body: bytes,
    *,
    label: str,
    raise_errors: bool = False,
) -> str:
    """Execute once and return the JSON object Azure DevOps answers with.

    Any other answer, such as a sign-in page, leaves the outcome unknown. Opt-in
    typed failures allow a caller to reconcile uncertain outcomes.
    """
    raw = http_request(
        method,
        url,
        content_type=content_type,
        body=body,
        label=label,
        stage="write",
        error_code="WRITE_FAILED",
        error_message=f"Failed to execute {label}; outcome may be unknown.",
        error_recovery="Check Azure DevOps for the resulting artifact before retrying manually.",
        raise_errors=raise_errors,
    )
    text = raw.decode("utf-8", errors="replace")
    try:
        answered = isinstance(json.loads(text), dict)
    except ValueError:
        answered = False
    if not answered:
        unknown_write(label, raise_errors=raise_errors)
    return redact_text(text) or ""


def unknown_write(label: str, *, raise_errors: bool = False) -> None:
    """Report an answer that doesn't show what the write did."""
    message = f"Azure DevOps answered {label} without a usable result. Outcome is unknown; the request may have been accepted."
    if raise_errors:
        raise AdoRequestError("WRITE_FAILED", "write", message)
    emit_error("WRITE_FAILED", "write", message, "Check Azure DevOps for the resulting artifact, and the PAT, before retrying manually.")
