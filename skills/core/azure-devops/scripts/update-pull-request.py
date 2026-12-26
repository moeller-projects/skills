#!/usr/bin/env python3
"""Change the description of one active Azure DevOps PR, or link one work item to it.

Inputs: the PR (URL, or identifiers and ADO environment variables), and either
--description-file or --work-item-id. --confirm on a description also needs
--expected-sha256 from the approved preview.
Outputs: preview JSON with the PR's present state, or a result record.
Side effects: GETs always. One PATCH only with --confirm. Touches nothing else.
Requires Python 3.9+, standard library only. Run with: python scripts/update-pull-request.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib

ACTION = "update-pull-request"
GUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def positive_id(value: str, name: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,9}", value or "") or int(value) > 2147483647:
        lib.emit_error("PARSE_FAILED", "parse", f"Invalid {name}.", "Provide a positive integer.")
    return int(value)


def resolve_target(args: argparse.Namespace) -> dict:
    flags = {"organization": "ADO_ORGANIZATION", "project": "ADO_PROJECT",
             "repository_id": "ADO_REPOSITORY_ID", "pull_request_id": "ADO_PULL_REQUEST_ID"}
    if args.pull_request_url is not None:
        target = lib.parse_pull_request_url(args.pull_request_url)
        if target is None or any(getattr(args, key) for key in flags):
            lib.emit_error("PARSE_FAILED", "parse", "Expected one valid PR URL without other target flags.", f"Use {lib.PR_URL_HINT}")
        return target
    target = {key: getattr(args, key) or os.environ.get(env, "") for key, env in flags.items()}
    missing = [key for key, value in target.items() if not value.strip()]
    if missing:
        lib.emit_blocker("MISSING_INPUT", missing, "Provide the PR URL or its complete identifiers.")
    target["pull_request_id"] = positive_id(target["pull_request_id"], "pull request id")
    return target


def get(url: str, label: str, *, raise_errors: bool = False):
    return lib.http_get_json(url, label=label, error_code="FETCH_FAILED", error_message=f"Failed to fetch {label}.",
                             error_recovery="Check AZURE_DEVOPS_PAT, identifiers, and network connectivity.",
                             raise_errors=raise_errors)


def plain(text) -> str:
    """Compare texts without line-ending or trailing-space differences."""
    return (text or "").replace("\r\n", "\n").rstrip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pull-request-url")
    parser.add_argument("--organization")
    parser.add_argument("--project")
    parser.add_argument("--repository-id")
    parser.add_argument("--pull-request-id")
    change = parser.add_mutually_exclusive_group(required=True)
    change.add_argument("--description-file", help="UTF-8 file with the complete new description")
    change.add_argument("--work-item-id", help="work item to link")
    parser.add_argument("--expected-sha256", help="preconditions.expected_sha256 from the approved preview")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    target = resolve_target(args)
    describe = args.description_file is not None
    if describe:
        new = lib.pr_description("", args.description_file)
        if not new.strip():
            lib.emit_error("PARSE_FAILED", "parse", "The new description is empty.", "Provide the complete new description.")
        if args.confirm and not args.expected_sha256:
            lib.emit_error("PARSE_FAILED", "parse", "--confirm needs --expected-sha256.", "Copy it from the approved preview.")
    else:
        work_item = positive_id(args.work_item_id, "work item id")

    org, project, repo = (lib.quote_segment(target[key], name=key) for key in ("organization", "project", "repository_id"))
    number = target["pull_request_id"]
    pr_url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/pullRequests/{number}"
    version = f"?api-version={lib.API_VERSION}"

    def present(raise_errors: bool = False):
        """Return what the PR holds now: its description, or the IDs of its linked work items."""
        url, label = (pr_url, "pull request") if describe else (pr_url + "/workitems", "linked work items")
        data = get(url + version, label, raise_errors=raise_errors)
        try:
            return data.get("description") or "" if describe else sorted(int(item["id"]) for item in data["value"])
        except (AttributeError, KeyError, TypeError, ValueError):
            raise lib.AdoRequestError("PARSE_FAILED", "parse", f"Unexpected {label} response.") from None

    def done(state) -> bool:
        return plain(state) == plain(new) if describe else work_item in state

    pull = get(pr_url + version, "pull request")
    if not isinstance(pull, dict) or pull.get("pullRequestId") != number:
        lib.emit_error("PARSE_FAILED", "parse", "The response isn't the requested pull request.", "Check the identifiers.")
    if pull.get("status") != "active":
        lib.emit_error("PARSE_FAILED", "parse", f"The pull request is {pull.get('status')}, not active.", "Ask the user how to continue.")
    if describe:
        before = pull.get("description") or ""
        if lib.redact_text(before) != before:
            lib.emit_error("PARSE_FAILED", "parse", "The present description seems to contain a credential.",
                           "Ask the user to edit the description by hand and to revoke the credential.")
        digest = hashlib.sha256(before.encode("utf-8")).hexdigest()
        url, content_type, body = pr_url + version, "application/json", {"description": new}
        scopes = ["Code: Read & write", "OAuth: vso.code_write"]
    else:
        try:
            before = present()
        except lib.AdoRequestError as exc:
            lib.emit_error(exc.code, exc.stage, str(exc), "Check the identifiers and retry.")
        repository = pull.get("repository") or {}
        ids = [(repository.get("project") or {}).get("id") or "", repository.get("id") or ""]
        if not all(GUID.fullmatch(value) for value in ids):
            lib.emit_error("PARSE_FAILED", "parse", "The pull request has no repository or project ID.", "Link the work item by hand.")
        # Azure DevOps stores the link on the work item, so it can live in another project.
        url = f"https://dev.azure.com/{org}/_apis/wit/workitems/{work_item}{version}"
        content_type = "application/json-patch+json"
        body = [{"op": "add", "path": "/relations/-", "value": {
            "rel": "ArtifactLink", "url": f"vstfs:///Git/PullRequestId/{ids[0]}%2F{ids[1]}%2F{number}",
            "attributes": {"name": "Pull Request"}}}]
        scopes = ["Work Items: Read & write", "OAuth: vso.work_write"]

    if done(before):
        print(json.dumps({"action_type": ACTION, "dry_run": not args.confirm, "result": "unchanged",
                          "message": "The pull request already has this content. Nothing to write."}))
        return 0
    if not args.confirm:
        plan = {"action_type": ACTION, "dry_run": True, "requires_confirmation": True, "risk": "high", "method": "PATCH",
                "url": url, "content_type": content_type, "required_scopes": scopes, "body": body,
                "current": {"title": lib.redact_text(pull.get("title")), "is_draft": pull.get("isDraft"),
                            "description" if describe else "linked_work_items": before}}
        if describe:
            plan["preconditions"] = {"expected_sha256": digest}
        print(json.dumps(plan))
        return 0
    if describe and digest != args.expected_sha256:
        lib.emit_error("STALE_DESCRIPTION", "write", "Someone changed the description since the preview. Nothing was written.",
                       "Merge the new text, then preview and approve again.")

    outcome, message = "confirmed", ""
    try:
        lib.http_write_json("PATCH", content_type, url, json.dumps(body).encode("utf-8"), label=ACTION, raise_errors=True)
    except lib.AdoRequestError as exc:
        outcome, message = exc.outcome, str(exc)
    # Only the read-back shows what the pull request holds now.
    try:
        reached = done(present(raise_errors=True))
    except lib.AdoRequestError:
        reached = False
    if reached:
        result = {"confirmed": "updated", "rejected": "unchanged"}.get(outcome, "present-after-uncertain-write")
    elif outcome == "rejected":
        result = "rejected"
    else:
        result = "uncertain"
        message = message or "The read-back doesn't show the change. Check the pull request before another attempt."
    print(json.dumps({"action_type": ACTION, "dry_run": False, "result": result, "write_outcome": outcome,
                      "pull_request_id": number, "message": lib.redact_text(message)}))
    return 0 if reached else 1


if __name__ == "__main__":
    sys.exit(main())
