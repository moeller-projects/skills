#!/usr/bin/env python3
"""Internal fixed-endpoint PR thread inputs and canonical freshness snapshots.

Inputs: sibling scripts' CLI values and ADO thread JSON. Outputs: validated,
redacted snapshots or ValueError. Side effects: GET only via fetch_snapshot.
Requires Python 3.9+, stdlib only. Import from sibling scripts; do not run directly.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from urllib.parse import unquote

import _ado_lib as lib

STATUSES = ("unknown", "active", "fixed", "wontFix", "closed", "byDesign", "pending")
COMMENT_TYPES = ("unknown", "text", "codeChange", "system")
TARGET_ENV = {"organization": "ADO_ORGANIZATION", "project": "ADO_PROJECT",
              "repository_id": "ADO_REPOSITORY_ID", "pull_request_id": "ADO_PULL_REQUEST_ID"}


def positive_id(value):
    if isinstance(value, bool) or not re.fullmatch(r"[0-9]+", str(value)) or not 0 < int(value) <= 2147483647:
        raise ValueError("PR, thread, and comment IDs must be positive int32 values.")
    return int(value)


def enum_name(value, names):
    if type(value) is int and 0 <= value < len(names):
        value = names[value]
    if not isinstance(value, str) or value not in names or value == "unknown":
        raise ValueError("Missing or unknown thread/comment enum value.")
    return value


def parse_args(argv, *, writer=False):
    """Keep URL identity independent of environment defaults and reject duplicate flags."""
    flags = {"--organization": "organization", "--project": "project", "--repository-id": "repository_id",
             "--pull-request-id": "pull_request_id", "--pull-request-url": "url", "--thread-id": "thread_id"}
    if writer:
        flags.update({"--status": "status", "--expected-snapshot": "expected_snapshot",
                      "--expected-fingerprint": "expected_fingerprint"})
    values, seen = {}, set()
    index = 0
    while index < len(argv):
        flag = argv[index]
        if flag in seen:
            raise ValueError("Duplicate arguments are not allowed.")
        seen.add(flag)
        if writer and flag == "--confirm":
            values["confirm"] = True
            index += 1
            continue
        if flag not in flags:
            raise ValueError("Unsupported argument for the targeted thread operation.")
        if index + 1 >= len(argv) or argv[index + 1].startswith("--") or not argv[index + 1]:
            raise ValueError("An argument value is missing.")
        values[flags[flag]] = argv[index + 1]
        index += 2
    if "url" in values:
        if any(key in values for key in TARGET_ENV):
            raise ValueError("Use either a PR URL or explicit target flags, not both; resolve aliases upstream.")
        parsed = lib.parse_pull_request_url(values["url"])
        if parsed is None:
            raise ValueError("Invalid Azure DevOps pull request URL.")
        target = {key: unquote(value) if isinstance(value, str) else value for key, value in parsed.items()}
    else:
        target = {key: values.get(key, os.environ.get(env, "")) for key, env in TARGET_ENV.items()}
    if any(not value for value in target.values()) or "thread_id" not in values:
        raise ValueError("Provide the PR target and --thread-id.")
    for key, identifier in (("organization", "organization name"), ("project", "project GUID"),
                            ("repository_id", "repository GUID")):
        lib.quote_segment(target[key], name=key)
        if lib.redact_text(target[key]) != target[key] or "[REDACTED]" in target[key]:
            raise ValueError(f"Redaction prevents exact target binding. Supply a verified {identifier}.")
    target["pull_request_id"] = positive_id(target["pull_request_id"])
    result = {"target": target, "thread_id": positive_id(values["thread_id"])}
    if writer:
        if values.get("status") not in STATUSES[1:]:
            raise ValueError("--status must be active, fixed, wontFix, closed, byDesign, or pending (API names).")
        if "expected_snapshot" not in values:
            raise ValueError("Provide --expected-snapshot from a targeted thread fetch.")
        if values.get("confirm") and "expected_fingerprint" not in values:
            raise ValueError("--confirm requires --expected-fingerprint from the approved status preview.")
        result.update(status=values["status"], expected_snapshot=values["expected_snapshot"],
                      expected_fingerprint=values.get("expected_fingerprint"), confirm=values.get("confirm", False))
    return result


def thread_url(target, thread_id):
    org, project, repo = (lib.quote_segment(target[key], name=key) for key in ("organization", "project", "repository_id"))
    pr, thread = positive_id(target["pull_request_id"]), positive_id(thread_id)
    return f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/pullRequests/{pr}/threads/{thread}?api-version={lib.API_VERSION}"


def _boolean(value):
    if type(value) is not bool:
        raise ValueError("Malformed deletion state in thread data.")
    return value


def _date(value):
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise ValueError("Malformed comment timestamp.")
    return value


def _validate_parents(parents):
    """Every reply chain must reach a root, regardless of API response order."""
    resolved = {0}
    for comment_id in parents:
        path = set()
        while comment_id not in resolved:
            if comment_id not in parents:
                raise ValueError("Incomplete thread: a parent comment is missing.")
            if comment_id in path:
                raise ValueError("Malformed thread: cyclic parent comment references.")
            path.add(comment_id)
            comment_id = parents[comment_id]
        resolved.update(path)


def snapshot(raw, target, thread_id):
    """Canonicalize the complete single-thread response; ignore system chatter, not deletion evidence."""
    if not isinstance(raw, dict) or positive_id(raw.get("id")) != positive_id(thread_id):
        raise ValueError("Thread response identity does not match the requested thread.")
    if not isinstance(raw.get("comments"), list) or raw.get("continuationToken"):
        raise ValueError("Thread response is incomplete: a complete comments array is required.")
    comments, parents, system_ids = [], {}, set()
    for comment in raw["comments"]:
        if not isinstance(comment, dict):
            raise ValueError("Malformed thread comment.")
        kind = enum_name(comment.get("commentType"), COMMENT_TYPES)
        comment_id = positive_id(comment.get("id"))
        if comment_id in parents:
            raise ValueError("Duplicate comment IDs in thread response.")
        parent = comment.get("parentCommentId", 0)
        if type(parent) is not int or parent < 0:
            raise ValueError("Malformed parent comment ID.")
        parents[comment_id] = parent
        if kind == "system":
            system_ids.add(comment_id)
            continue
        deleted = _boolean(comment.get("isDeleted", False))
        author = comment.get("author") or {}
        author_id = author.get("id") if isinstance(author, dict) else None
        content = comment.get("content")
        updated = _date(comment.get("lastUpdatedDate"))
        content_updated = _date(comment.get("lastContentUpdatedDate"))
        if not deleted and (not isinstance(author_id, str) or not author_id.strip() or
                            not isinstance(content, str) or not (updated or content_updated)):
            raise ValueError("Live comments require stable author IDs, content, and edit timestamps.")
        if deleted and (author_id is not None and not isinstance(author_id, str) or content is not None and not isinstance(content, str)):
            raise ValueError("Malformed deleted comment.")
        comments.append({"comment_id": comment_id, "parent_comment_id": parent, "author_id": author_id,
                         "comment_type": kind, "content": content, "is_deleted": deleted,
                         "published_date": _date(comment.get("publishedDate")), "last_updated_date": updated,
                         "last_content_updated_date": content_updated})
    _validate_parents(parents)
    result = {"snapshot_version": 1, "target": dict(target), "thread_id": positive_id(thread_id),
              "status": enum_name(raw.get("status"), STATUSES),
              "is_deleted": _boolean(raw.get("isDeleted", False)),
              "comments": sorted(comments, key=lambda item: item["comment_id"])}
    # Keep only the IDs needed to validate filtered parents when reopening this file.
    system_parents = system_ids.intersection(c["parent_comment_id"] for c in comments)
    if system_parents:
        result["system_parent_ids"] = sorted(system_parents)
    return lib.redact_value(result)


def validate_snapshot(value, target, thread_id):
    """Use exactly the fetcher's canonical shape, without accepting partial handoffs or aliases."""
    if not isinstance(value, dict) or value.get("snapshot_version") != 1 or type(value.get("snapshot_version")) is not int:
        raise ValueError("Expected a version 1 targeted thread snapshot.")
    bound = value.get("target")
    if (not isinstance(bound, dict) or type(bound.get("pull_request_id")) is not int or bound != target
            or type(value.get("thread_id")) is not int or value["thread_id"] != thread_id):
        raise ValueError("Snapshot is bound to another PR target or thread.")
    if not isinstance(value.get("comments"), list):
        raise ValueError("Snapshot comments array is missing.")
    system_parents = value.get("system_parent_ids", [])
    if not isinstance(system_parents, list):
        raise ValueError("Malformed system parent IDs.")
    try:
        raw = {"id": value["thread_id"], "status": value["status"], "isDeleted": value["is_deleted"], "comments": [
            {"id": c["comment_id"], "parentCommentId": c["parent_comment_id"], "author": {"id": c["author_id"]},
             "commentType": c["comment_type"], "content": c["content"], "isDeleted": c["is_deleted"],
             "publishedDate": c["published_date"], "lastUpdatedDate": c["last_updated_date"],
             "lastContentUpdatedDate": c["last_content_updated_date"]} for c in value["comments"]]}
    except (KeyError, TypeError):
        raise ValueError("Snapshot is incomplete or malformed.") from None
    raw["comments"].extend({"id": parent, "commentType": "system"} for parent in system_parents)
    canonical = snapshot(raw, target, thread_id)
    if canonical != value:
        raise ValueError("Snapshot is not canonical; fetch it again rather than editing its fields.")
    return canonical


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def fetch_snapshot(target, thread_id, *, raise_errors=False):
    raw = lib.http_get_json(thread_url(target, thread_id), label="PR thread", error_code="FETCH_FAILED",
                            error_message="Failed to fetch the exact PR thread.",
                            error_recovery="Check authentication and target identifiers; do not write without a complete refresh.",
                            raise_errors=raise_errors)
    return snapshot(raw, target, thread_id)
