#!/usr/bin/env python3
"""No-network regression tests for targeted PR snapshots and guarded status writes.

Inputs: sibling scripts. Outputs: unittest results. Side effects: temporary files
and mocked HTTP only. Run only with test permission: python tests/test-pr-thread-status.py
Requires Python 3.9+, standard library only.
"""
from __future__ import annotations

import contextlib
import copy
import http.client
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _ado_lib as lib


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TARGET = {"organization": "org", "project": "project name", "repository_id": "repo", "pull_request_id": 123}
URL = "https://dev.azure.com/org/project%20name/_git/repo/pullrequest/123"
THREAD_URL = "https://dev.azure.com/org/project%20name/_apis/git/repositories/repo/pullRequests/123/threads/99?api-version=7.1"


def thread(status="active"):
    return {"id": 99, "status": status, "isDeleted": False, "comments": [
        {"id": 1, "parentCommentId": 0, "commentType": "text", "content": "Handle empty input.",
         "author": {"id": "reviewer-id"}, "isDeleted": False,
         "publishedDate": "2026-01-01T10:00:00Z", "lastUpdatedDate": "2026-01-01T10:00:00Z"}
    ]}


class ThreadStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = load("_pr_threads")
        cls.writer = load("set-pr-thread-status")
        cls.fetcher = load("fetch-pr-comments")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "snapshot.json"
        self.expected = self.threads.snapshot(thread(), TARGET, 99)
        self.save(self.expected)

    def save(self, value):
        self.path.write_text(json.dumps(value), encoding="utf-8")

    def args(self, *extra):
        return ["--pull-request-url", URL, "--thread-id", "99", "--expected-snapshot", str(self.path), "--status", "fixed", *extra]

    def call(self, argv=None, responses=None, write=None):
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(lib, "require_pat", return_value="test-only"), \
             patch.object(lib, "http_get_json", side_effect=responses or []) as get, \
             patch.object(lib, "http_write_json", side_effect=write) as post, \
             contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                code = self.writer.main(self.args() if argv is None else argv)
            except SystemExit as exc:
                code = exc.code
        return code, json.loads(output.getvalue()) if output.getvalue() else None, get, post, errors.getvalue()

    def test_snapshot_normalizes_enums_sorts_comments_and_redacts(self):
        source = thread(1)
        source["comments"][0]["commentType"] = 1
        source["comments"][0]["content"] = "Bearer abc.def"
        source["comments"].append({"id": 2, "commentType": "system", "content": "update"})
        snap = self.threads.snapshot(source, TARGET, 99)
        self.assertEqual("active", snap["status"])
        self.assertEqual(1, len(snap["comments"]))
        self.assertIn("[REDACTED]", snap["comments"][0]["content"])
        self.assertEqual(snap, self.threads.validate_snapshot(snap, TARGET, 99))
        self.assertEqual(self.threads.fingerprint(snap), self.threads.fingerprint(copy.deepcopy(snap)))

    def test_targeted_fetch_uses_one_get_and_no_work_item_scope(self):
        output = io.StringIO()
        with patch.object(lib, "http_get_json", return_value=thread()) as get, contextlib.redirect_stdout(output):
            self.assertEqual(0, self.fetcher.main(["--pull-request-url", URL, "--thread-id", "99"]))
        self.assertEqual(self.expected, json.loads(output.getvalue()))
        self.assertEqual(THREAD_URL, get.call_args.args[0])
        get.assert_called_once()

    def test_targeted_fetch_rejects_raw_flag_and_malformed_thread(self):
        with contextlib.redirect_stderr(io.StringIO()), patch.object(lib, "http_get_json") as get:
            with self.assertRaises(SystemExit):
                self.fetcher.main(["--pull-request-url", URL, "--thread-id", "99", "--include-raw-threads"])
            get.assert_not_called()
        for bad in ({}, {"id": 99, "status": "active"}, dict(thread(), id=100), dict(thread(), comments=None)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.threads.snapshot(bad, TARGET, 99)

    def test_dry_run_is_offline_exact_and_secret_free_for_all_statuses(self):
        for status in ("active", "fixed", "wontFix", "closed", "byDesign", "pending"):
            with self.subTest(status=status), patch.dict(os.environ, {"AZURE_DEVOPS_PAT": "private-current-secret"}):
                args = self.args()
                args[-1] = status
                code, plan, get, write, _ = self.call(args)
                self.assertEqual(0, code)
                self.assertEqual({
                    "action_type": "set-pr-thread-status", "dry_run": True, "requires_confirmation": True,
                    "risk": "high", "method": "PATCH", "url": THREAD_URL, "content_type": "application/json",
                    "required_scopes": ["OAuth: vso.code_write", "OAuth: vso.threads_full"], "body": {"status": status},
                    "preconditions": {"expected_status": "active", "snapshot_fingerprint": self.threads.fingerprint(self.expected)},
                }, plan)
                self.assertNotIn("private-current-secret", json.dumps(plan))
                get.assert_not_called()
                write.assert_not_called()

    def test_bad_arguments_are_rejected_without_network(self):
        bad = [self.args("--thread-id", "100"), self.args("--confirm", "--confirm"),
               self.args("--organization", "different"), self.args("--arbitrary-url", "https://evil.invalid")]
        for flag, values in (("--status", ["unknown", "resolved", "2", "FIXED"]),
                             ("--thread-id", ["0", "-1", "1.5", "2147483648"]),
                             ("--pull-request-url", [URL.replace("123", "0"), "https://evil.invalid/pr/1"])):
            for value in values:
                args = self.args()
                args[args.index(flag) + 1] = value
                bad.append(args)
        bad.append(["--thread-id"])
        for args in bad:
            with self.subTest(args=args):
                code, _, get, write, _ = self.call(args)
                self.assertNotEqual(0, code)
                get.assert_not_called()
                write.assert_not_called()

    def test_url_beats_environment_and_explicit_names_are_safely_encoded(self):
        with patch.dict(os.environ, {"ADO_ORGANIZATION": "wrong", "ADO_PROJECT": "wrong", "ADO_REPOSITORY_ID": "wrong", "ADO_PULL_REQUEST_ID": "456"}):
            parsed = self.threads.parse_args(self.args(), writer=True)
            self.assertEqual(TARGET, parsed["target"])
        for segment in ("..", "repo/other", "repo?x=y", "repo%2Fother", "repo\\other", "repo\nother"):
            with self.subTest(segment=segment), contextlib.redirect_stderr(io.StringIO()), self.assertRaises((ValueError, SystemExit)):
                self.threads.parse_args(["--organization", "org", "--project", "project", "--repository-id", segment, "--pull-request-id", "123", "--thread-id", "99"])

    def test_snapshot_must_match_target_and_be_complete(self):
        bad_values = []
        for key in ("target", "comments", "status", "snapshot_version"):
            value = copy.deepcopy(self.expected)
            del value[key]
            bad_values.append(value)
        value = copy.deepcopy(self.expected)
        value["target"]["repository_id"] = "other"
        bad_values.append(value)
        for value in bad_values:
            self.save(value)
            code, _, get, write, _ = self.call()
            self.assertNotEqual(0, code)
            get.assert_not_called()
            write.assert_not_called()

    def test_confirm_without_pat_has_no_network(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(lib, "http_get_json") as get, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self.writer.main(self.args("--confirm"))
            get.assert_not_called()

    def test_successful_write_checks_snapshot_body_and_readback(self):
        fixed = thread("fixed")
        code, result, get, write, _ = self.call(self.args("--confirm"), [thread(), fixed], lambda *a, **k: json.dumps(fixed))
        self.assertEqual(0, code)
        self.assertEqual("updated", result["status_result"])
        self.assertEqual("confirmed", result["write_outcome"])
        self.assertTrue(result["mutation_attempted"])
        self.assertEqual("verified", result["verification"])
        self.assertEqual(2, get.call_count)
        write.assert_called_once()
        self.assertEqual(("PATCH", "application/json", THREAD_URL), write.call_args.args[:3])
        self.assertEqual({"status": "fixed"}, json.loads(write.call_args.args[3]))

    def test_new_reviewer_activity_at_writer_get_blocks_patch(self):
        for changed in ("content", "author", "deletion", "status", "new-comment"):
            current = thread()
            if changed == "content": current["comments"][0]["content"] = "Actually handle null too."
            elif changed == "author": current["comments"][0]["author"]["id"] = "another-reviewer"
            elif changed == "deletion": current["comments"][0]["isDeleted"] = True
            elif changed == "status": current["status"] = "pending"
            else:
                comment = copy.deepcopy(current["comments"][0])
                comment.update(id=2, content="Another issue")
                current["comments"].append(comment)
            with self.subTest(changed=changed):
                code, result, _, write, _ = self.call(self.args("--confirm"), [current])
                self.assertEqual(1, code)
                self.assertEqual("blocked", result["status_result"])
                self.assertFalse(result["mutation_attempted"])
                write.assert_not_called()

    def test_deleted_system_only_and_empty_threads_cannot_be_changed(self):
        deleted = dict(thread(), isDeleted=True)
        system = dict(thread(), comments=[{"id": 1, "commentType": "system"}])
        for current in (deleted, system, dict(thread(), comments=[])):
            self.save(self.threads.snapshot(current, TARGET, 99))
            code, result, _, write, _ = self.call(self.args("--confirm"), [current])
            self.assertEqual(1, code)
            self.assertFalse(result["mutation_attempted"])
            write.assert_not_called()

    def test_already_fixed_is_noop_but_changed_discussion_still_blocks(self):
        code, result, _, write, _ = self.call(self.args("--confirm"), [thread("fixed")])
        self.assertEqual(0, code)
        self.assertEqual("unchanged", result["status_result"])
        write.assert_not_called()
        fixed = thread("fixed")
        fixed["comments"][0]["content"] = "Still broken."
        code, result, _, write, _ = self.call(self.args("--confirm"), [fixed])
        self.assertEqual(1, code)
        write.assert_not_called()

    def test_unknown_write_is_reconciled_without_replay_or_causal_claim(self):
        error = lib.AdoRequestError("WRITE_FAILED", "write", "transport failed", outcome="unknown")
        code, result, get, write, _ = self.call(self.args("--confirm"), [thread(), thread("fixed")], error)
        self.assertEqual(0, code)
        self.assertEqual("observed-after-uncertain-write", result["status_result"])
        self.assertEqual("unknown", result["write_outcome"])
        self.assertEqual(2, get.call_count)
        write.assert_called_once()

    def test_rejection_and_failed_readback_keep_attempt_state(self):
        rejected = lib.AdoRequestError("MISSING_AUTH", "write", "denied", outcome="rejected", http_status=403)
        code, result, get, write, _ = self.call(self.args("--confirm"), [thread()], rejected)
        self.assertEqual(1, code)
        self.assertEqual("rejected", result["write_outcome"])
        self.assertTrue(result["mutation_attempted"])
        get.assert_called_once()
        failed_get = lib.AdoRequestError("FETCH_FAILED", "fetch", "unavailable")
        code, result, _, write, _ = self.call(self.args("--confirm"), [thread(), failed_get], lambda *a, **k: json.dumps(thread("fixed")))
        self.assertEqual(1, code)
        self.assertTrue(result["mutation_attempted"])
        self.assertEqual("confirmed", result["write_outcome"])
        self.assertEqual("uncertain", result["status_result"])
        write.assert_called_once()

    def test_malformed_write_response_and_concurrent_readback_are_not_success_claims(self):
        code, result, _, write, _ = self.call(self.args("--confirm"), [thread(), thread("fixed")], lambda *a, **k: "not-json")
        self.assertEqual(0, code)
        self.assertEqual("observed-after-uncertain-write", result["status_result"])
        changed = thread("fixed")
        changed["comments"][0]["content"] = "New concern"
        code, result, _, write, _ = self.call(self.args("--confirm"), [thread(), changed], lambda *a, **k: json.dumps(thread("fixed")))
        self.assertEqual(1, code)
        self.assertEqual("concurrent-change", result["verification"])
        write.assert_called_once()

    def test_readback_status_mismatch_remains_unverified(self):
        code, result, _, write, _ = self.call(self.args("--confirm"), [thread(), thread("pending")], lambda *a, **k: json.dumps(thread("fixed")))
        self.assertEqual(1, code)
        self.assertEqual("uncertain", result["status_result"])
        self.assertEqual("pending", result["status_observed"])
        write.assert_called_once()

    def test_protocol_errors_preserve_attempt_records_and_do_not_replay_patch(self):
        def response(value):
            return contextlib.nullcontext(io.BytesIO(json.dumps(value).encode("utf-8")))
        for kind in (http.client.BadStatusLine, http.client.LineTooLong):
            for failed_stage in ("patch", "readback"):
                network = [response(thread()), kind("protocol error"), response(thread("fixed"))] if failed_stage == "patch" else [
                    response(thread()), response(thread("fixed")), kind("protocol error")]
                output = io.StringIO()
                with self.subTest(kind=kind, failed_stage=failed_stage), \
                     patch.object(lib, "require_pat", return_value="test"), patch.object(lib, "MAX_RETRIES", 0), \
                     patch.object(lib._HTTP_OPENER, "open", side_effect=network) as opened, contextlib.redirect_stdout(output):
                    code = self.writer.main(self.args("--confirm"))
                result = json.loads(output.getvalue())
                self.assertEqual(["GET", "PATCH", "GET"], [call.args[0].method for call in opened.call_args_list])
                self.assertTrue(result["mutation_attempted"])
                if failed_stage == "patch":
                    self.assertEqual(0, code)
                    self.assertEqual("unknown", result["write_outcome"])
                    self.assertEqual("observed-after-uncertain-write", result["status_result"])
                else:
                    self.assertEqual(1, code)
                    self.assertEqual("confirmed", result["write_outcome"])
                    self.assertEqual("read-back-failed", result["verification"])
                    self.assertEqual("uncertain", result["status_result"])
        with patch.object(lib, "require_pat", return_value="test"), \
             patch.object(lib._HTTP_OPENER, "open", side_effect=http.client.BadStatusLine("legacy")) as opened:
            with self.assertRaises(http.client.BadStatusLine):
                lib.http_write_json("POST", "application/json", THREAD_URL, b"{}", label="test")
            opened.assert_called_once()

    def test_typed_get_keeps_bounded_retries_and_reports_bad_json(self):
        kwargs = dict(label="test", error_code="FETCH_FAILED", error_message="failed", error_recovery="retry", raise_errors=True)
        response = contextlib.nullcontext(io.BytesIO(b"{}"))
        with patch.object(lib, "require_pat", return_value="test"), patch.object(lib.time, "sleep"), \
             patch.object(lib._HTTP_OPENER, "open", side_effect=[urllib.error.URLError("test"), response]) as opened:
            self.assertEqual({}, lib.http_get_json(THREAD_URL, **kwargs))
            self.assertEqual(2, opened.call_count)
        with patch.object(lib, "require_pat", return_value="test"), patch.object(lib.time, "sleep"), \
             patch.object(lib, "MAX_RETRIES", 1), patch.object(lib._HTTP_OPENER, "open", side_effect=urllib.error.URLError("test")) as opened:
            with self.assertRaises(lib.AdoRequestError):
                lib.http_get_json(THREAD_URL, **kwargs)
            self.assertEqual(2, opened.call_count)
        with patch.object(lib, "require_pat", return_value="test"), \
             patch.object(lib._HTTP_OPENER, "open", return_value=contextlib.nullcontext(io.BytesIO(b"not-json"))):
            with self.assertRaises(lib.AdoRequestError) as caught:
                lib.http_get_json(THREAD_URL, **kwargs)
            self.assertEqual("PARSE_FAILED", caught.exception.code)

    def test_typed_transport_failures_never_replay_patch_and_preserve_legacy_errors(self):
        for status in (302, 401, 403, 404, 409, 429, 500):
            error = urllib.error.HTTPError(THREAD_URL, status, "test", {}, None)
            with self.subTest(status=status), patch.object(lib, "require_pat", return_value="test"), \
                 patch.object(lib._HTTP_OPENER, "open", side_effect=error) as opened:
                with self.assertRaises(lib.AdoRequestError) as caught:
                    lib.http_write_json("PATCH", "application/json", THREAD_URL, b"{}", label="test", raise_errors=True)
                self.assertEqual("rejected" if status in (401, 403, 404, 409) else "unknown", caught.exception.outcome)
                opened.assert_called_once()
        with patch.object(lib, "require_pat", return_value="test"), \
             patch.object(lib._HTTP_OPENER, "open", side_effect=urllib.error.URLError("test")) as opened, \
             contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit):
                lib.http_write_json("POST", "application/json", THREAD_URL, b"{}", label="test")
            self.assertIn("Outcome is unknown", errors.getvalue())
            opened.assert_called_once()


if __name__ == "__main__":
    unittest.main()
