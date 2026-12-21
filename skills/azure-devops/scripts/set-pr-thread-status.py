#!/usr/bin/env python3
"""Set one ADO PR thread's status through an approved snapshot-bound PATCH.

Inputs: PR target, --thread-id, --status, --expected-snapshot, and the
preview's --expected-fingerprint for --confirm. ADO env for authentication.
Outputs: offline dry-run JSON or a redacted attempt/outcome/verification record.
Side effects: authenticated GETs and one PATCH only with --confirm.
Requires Python 3.9+, stdlib only. Run: python scripts/set-pr-thread-status.py --help
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib
import _pr_threads as threads

ACTION = "set-pr-thread-status"


def _report(result, code, message=None):
    if message:
        result["message"] = message
    print(json.dumps(lib.redact_value(result)))
    return code


def _failure(result, error, *, verification="unverified"):
    result.update(code=error.code if isinstance(error, lib.AdoRequestError) else "INVALID_THREAD_SNAPSHOT",
                  verification=verification,
                  status_result="uncertain" if result["mutation_attempted"] else "blocked")
    if isinstance(error, lib.AdoRequestError):
        result["http_status"] = error.http_status
    return _report(result, 1, str(error))


def _same_discussion(current, expected):
    return dict(current, status=expected["status"]) == expected


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--help" in argv:
        print("usage: set-pr-thread-status.py [--pull-request-url URL | --organization ORG --project PROJECT --repository-id ID --pull-request-id ID] --thread-id ID --status active|fixed|wontFix|closed|byDesign|pending --expected-snapshot FILE [--expected-fingerprint SHA256 [--confirm]]")
        print("For --confirm, supply the approved dry-run's preconditions.snapshot_fingerprint.")
        return 0
    try:
        args = threads.parse_args(argv, writer=True)
        target, thread_id, status = args["target"], args["thread_id"], args["status"]
        expected = threads.validate_snapshot(json.loads(Path(args["expected_snapshot"]).read_bytes()), target, thread_id)
    except (ValueError, OSError) as exc:
        lib.emit_error("PARSE_FAILED", "parse", lib.redact_text(str(exc)),
                       "Check --help and the exact target. Use the original snapshot and retain its preview fingerprint.")
    url = threads.thread_url(target, thread_id)
    body = {"status": status}
    snapshot_fingerprint = threads.fingerprint(expected)
    if args["expected_fingerprint"] is not None and args["expected_fingerprint"] != snapshot_fingerprint:
        lib.emit_error("PARSE_FAILED", "parse", "Snapshot fingerprint differs from the preview.",
                       "Use the approved snapshot or review the changed thread and its new preview before confirming.")
    if not args["confirm"]:
        print(json.dumps({"action_type": ACTION, "dry_run": True, "requires_confirmation": True,
                          "risk": "high", "method": "PATCH", "url": url, "content_type": "application/json",
                          "required_scopes": ["OAuth: vso.code_write", "OAuth: vso.threads_full"], "body": body,
                          "preconditions": {"expected_status": expected["status"], "snapshot_fingerprint": snapshot_fingerprint}}))
        return 0

    lib.require_pat()
    result = {"action_type": ACTION, "dry_run": False, "target": target, "thread_id": thread_id,
              "status_before": expected["status"], "status_proposed": status, "status_observed": None,
              "snapshot_fingerprint": snapshot_fingerprint, "mutation_attempted": False,
              "write_outcome": "not-attempted", "verification": "unverified", "status_result": "blocked"}
    try:
        current = threads.fetch_snapshot(target, thread_id, raise_errors=True)
    except (lib.AdoRequestError, ValueError) as exc:
        return _failure(result, exc)
    result["status_observed"] = current["status"]
    if current["is_deleted"] or not any(not c["is_deleted"] and c["content"].strip() for c in current["comments"]):
        return _report(result, 1, "Deleted, empty, or system-only threads cannot be changed.")
    if not _same_discussion(current, expected):
        result["code"] = "STALE_THREAD"
        return _report(result, 1, "Conversation/deletion state changed; re-triage only this thread before another preview.")
    if current["status"] == status:
        result.update(status_result="unchanged", verification="verified")
        return _report(result, 0, "Requested status already observed; no PATCH was attempted.")
    if current["status"] != expected["status"]:
        result["code"] = "STALE_THREAD"
        return _report(result, 1, "Thread status changed; do not overwrite it without a fresh preview.")

    # Once PATCH starts, only a successful read-back can establish the current status.
    result.update(mutation_attempted=True, status_observed=None)
    try:
        response = lib.http_write_json("PATCH", "application/json", url, json.dumps(body).encode("utf-8"),
                                       label=ACTION, raise_errors=True)
        result["write_outcome"] = "confirmed"
        try:
            returned = json.loads(response)
            valid_response = (isinstance(returned, dict) and threads.positive_id(returned.get("id")) == thread_id
                              and threads.enum_name(returned.get("status"), threads.STATUSES) == status)
        except ValueError:
            valid_response = False
        if not valid_response:
            result["write_outcome"] = "unknown"
            result["message"] = "Malformed or mismatched PATCH response; reconcile without repeating PATCH."
    except lib.AdoRequestError as exc:
        result.update(write_outcome=exc.outcome, code=exc.code, http_status=exc.http_status)
        if exc.outcome == "rejected":
            result["status_result"] = "failed"
            return _report(result, 1, "PATCH was rejected; no retry was attempted.")
        result["message"] = "PATCH outcome is unknown; only GET reconciliation follows."

    try:
        observed = threads.fetch_snapshot(target, thread_id, raise_errors=True)
    except (lib.AdoRequestError, ValueError) as exc:
        return _failure(result, exc, verification="read-back-failed")
    result["status_observed"] = observed["status"]
    if not _same_discussion(observed, expected):
        result.update(status_result="uncertain", verification="concurrent-change", code="STALE_THREAD")
        return _report(result, 1, "Meaningful state changed during the write; report the observed status, not discussion resolution. Do not roll it back automatically.")
    if observed["status"] != status:
        result.update(status_result="uncertain", verification="status-mismatch", code="WRITE_VERIFICATION_FAILED")
        return _report(result, 1, "Read-back does not show the requested status. Do not retry without reconciliation.")
    result.update(verification="verified", status_result="updated" if result["write_outcome"] == "confirmed" else "observed-after-uncertain-write")
    return _report(result, 0)


if __name__ == "__main__":
    raise SystemExit(main())
