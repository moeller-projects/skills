#!/usr/bin/env python3
"""run-validation.py

Purpose: Executable validation harness for azure-devops.
Inputs: Repository working tree containing the azure-devops skill directory.
Outputs: PASS lines to stdout; FAIL to stderr with exit code 1 on the first failure.
Side effects: Creates and removes temporary files only; no network calls.

Requires Python 3.9+, standard library only. Run with: python tests/run-validation.py
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
from unittest.mock import patch
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
sys.dont_write_bytecode = True

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
EXAMPLES_DIR = SKILL_DIR / "assets" / "examples"
GOLDENS_PATH = SKILL_DIR / "tests" / "goldens.json"
sys.path.insert(0, str(SCRIPTS_DIR))

NO_PAT_ENV = {
    key: os.environ[key]
    for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR")
    if key in os.environ
}

SCRIPT_TIMEOUT_SECONDS = 30


def passed(message: str) -> None:
    print(f"PASS: {message}")


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def run_script(
    name: str,
    *args: str,
    stdin_text: str | None = None,
    env: dict | None = None,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPTS_DIR / name), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=NO_PAT_ENV if env is None else env,
        timeout=SCRIPT_TIMEOUT_SECONDS,
        shell=False,
    )


def run_validator(stdin_text: str) -> subprocess.CompletedProcess:
    return run_script("validate-handoff.py", stdin_text=stdin_text)


def expect_ok(result: subprocess.CompletedProcess, message: str) -> None:
    if result.returncode != 0:
        fail(f"{message} (exit {result.returncode}): {result.stderr.strip()}")


def expect_fail_with(result: subprocess.CompletedProcess, needle: str, message: str) -> None:
    if result.returncode == 0:
        fail(message)
    if needle not in result.stderr:
        fail(f"{message} — stderr missing '{needle}': {result.stderr.strip()}")


def check_dry_run_goldens() -> None:
    """Compare write-script dry runs against the expected encoded URLs and payloads."""
    data = json.loads(GOLDENS_PATH.read_text(encoding="utf-8"))
    import _ado_lib
    for fixture in data["fixtures"]:
        result = run_script(fixture["script"], *fixture["argv"], env=NO_PAT_ENV)
        expect_ok(result, f"golden dry-run {fixture['name']} failed")
        actual = json.loads(result.stdout)
        if actual != fixture["expected"]:
            fail(
                f"golden dry-run {fixture['name']} output changed:\n"
                f"  expected: {json.dumps(fixture['expected'], sort_keys=True)}\n"
                f"  actual:   {json.dumps(actual, sort_keys=True)}"
            )
        spec = importlib.util.spec_from_file_location("writer", SCRIPTS_DIR / fixture["script"])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        response = io.StringIO()
        with patch.dict(os.environ, {**NO_PAT_ENV, "AZURE_DEVOPS_PAT": "dummy"}, clear=True), \
             patch.object(sys, "argv", [fixture["script"], *fixture["argv"], "--confirm"]), \
             patch.object(_ado_lib, "http_write_json", return_value='{"id": 1, "pullRequestId": 1}') as post, contextlib.redirect_stdout(response):
            if module.main() != 0:
                fail("mocked confirmation failed")
        if post.call_count != 1 or post.call_args.args[2] != actual["url"] or " " in actual["url"]:
            fail("confirmed endpoint must exactly match the encoded preview")
        if json.loads(post.call_args.args[3]) != actual["body"]:
            fail("confirmed payload differs from the preview")
        passed(f"golden and mocked confirmation {fixture['name']} agree")


def check_pull_request_answer() -> None:
    """A created PR counts only when the answer names it."""
    import _ado_lib
    spec = importlib.util.spec_from_file_location("create_pr", SCRIPTS_DIR / "create-pull-request.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    argv = ["create-pull-request.py", "--organization", "org", "--project", "p", "--repository-id", "r", "--source-branch", "feat/a",
            "--target-branch", "dev", "--title", "t", "--confirm"]
    for answer, good in (('{"pullRequestId": 81}', True), ('{"message": "x"}', False)):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", argv), patch.object(_ado_lib, "http_write_json", return_value=answer), \
             patch.dict(os.environ, {**NO_PAT_ENV, "AZURE_DEVOPS_PAT": "dummy-pat-value"}, clear=True), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = module.main()
            except SystemExit as exc:
                code = exc.code
        if (code == 0) != good or ("Outcome is unknown" in err.getvalue()) == good or bool(out.getvalue()) != good:
            fail(f"PR creation answered with {answer} was reported wrongly: {err.getvalue()}")
    passed("PR creation needs an answer with the PR ID")
    expect_fail_with(run_script(*["refs/remotes/origin/dev" if value == "dev" else value for value in argv[:-1]]),
                     "is not a branch on the server", "a remote-tracking ref was accepted as PR target")


def check_outgoing_text() -> None:
    """Every creating script refuses credentials and reads text from a file unchanged."""
    target = ["--organization", "o", "--project", "p"]
    pr = [*target, "--repository-id", "r", "--pull-request-id", "5"]
    secret = "ghp_" + "a1B2" * 9
    text = "Use `rm -rf x`, $(id) and \"quotes\"\nBearer tokens are fine"
    cases = (("create-pr-comment.py", pr, "--content", lambda body: body["comments"][0]["content"]),
             ("create-pr-comment.py", [*pr, "--mode", "reply", "--thread-id", "3"], "--content", lambda body: body["content"]),
             ("create-work-item-comment.py", [*target, "--work-item-id", "7"], "--text", lambda body: body["text"]),
             ("create-work-item.py", [*target, "--type", "Task", "--title", "t"], "--description", lambda body: body[1]["value"]))
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "text.md"
        for script, args, option, published in cases:
            file.write_text(text + "\n", encoding="utf-8")
            result = run_script(script, *args, option + "-file", str(file), env=NO_PAT_ENV)
            expect_ok(result, f"{script} {option}-file failed")
            if published(json.loads(result.stdout)["body"]) != text:
                fail(f"{script} changed the text of {option}-file")
            expect_fail_with(run_script(script, *args, option, "x", option + "-file", str(file), env=NO_PAT_ENV),
                             "can't be combined", f"{script} accepted two texts")
            expect_fail_with(run_script(script, *args, option + "-file", str(file) + ".missing", env=NO_PAT_ENV),
                             "can't be read", f"{script} accepted a missing file")
            file.write_text(secret, encoding="utf-8")
            for source in ((option, secret), (option + "-file", str(file))):
                result = run_script(script, *args, *source, env=NO_PAT_ENV)
                expect_fail_with(result, "credential", f"{script} accepted a credential")
                if secret in result.stdout + result.stderr:
                    fail(f"{script} showed a credential")
    item = [*target, "--type", "Task", "--title"]
    for extra in ([secret], ["t", "--fields-json", json.dumps({"System.Tags": secret})]):
        expect_fail_with(run_script("create-work-item.py", *item, *extra, env=NO_PAT_ENV), "credential", "a work-item field held a credential")
    result = run_script("create-pull-request.py", *target, "--repository-id", "r", "--source-branch", "s", "--target-branch", "dev",
                        "--title", f"Fix {secret}", env=NO_PAT_ENV)
    expect_fail_with(result, "credential", "a PR title held a credential")
    if secret in result.stdout + result.stderr:
        fail("the PR preview showed a credential from the title")
    passed("published text refuses credentials and survives the shell through a file")


def check_pull_request_update() -> None:
    """Drive the PR update script against a small fake of the three endpoints it uses."""
    import _ado_lib
    spec = importlib.util.spec_from_file_location("update_pr", SCRIPTS_DIR / "update-pull-request.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    guid = "11111111-2222-3333-4444-555555555555"
    pull = {"pullRequestId": 12, "status": "active", "title": "t", "isDraft": False, "description": "old\r\n\r\nby hand",
            "repository": {"id": guid, "project": {"id": guid}}}
    links, writes = [{"id": "7"}], []
    failure = None

    def fake_get(url, **_):
        return {"value": links} if "/workitems?" in url else pull

    def fake_write(method, content_type, url, body, **_):
        writes.append((method, content_type, url, json.loads(body)))
        if failure is None or failure == "late":
            if "/_apis/wit/" in url:
                links.append({"id": url.split("/")[-1].split("?")[0]})
            else:
                pull.update(json.loads(body))
        if failure is not None:
            raise _ado_lib.AdoRequestError("WRITE_FAILED", "write", "no permission", outcome="unknown" if failure == "late" else failure)
        return "{}"

    def run(*argv):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["update-pull-request.py", "--pull-request-url",
                                        "https://dev.azure.com/org/My%20Project/_git/repo/pullrequest/12", *argv]), \
             patch.object(_ado_lib, "http_get_json", fake_get), patch.object(_ado_lib, "http_write_json", fake_write), \
             patch.dict(os.environ, {**NO_PAT_ENV, "AZURE_DEVOPS_PAT": "dummy-pat-value"}, clear=True), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = module.main()
            except SystemExit as exc:
                code = exc.code
        return code, json.loads(out.getvalue()) if out.getvalue().startswith("{") else err.getvalue()

    with tempfile.TemporaryDirectory() as folder:
        text = Path(folder) / "body.md"
        text.write_text("new\n\nby hand\n", encoding="utf-8")
        change = ("--description-file", str(text))
        code, plan = run(*change)
        if code != 0 or writes or plan["body"] != {"description": "new\n\nby hand"} or plan["method"] != "PATCH":
            fail(f"PR description preview is wrong or wrote something: {plan}")
        if plan["current"]["description"] != "old\r\n\r\nby hand" or not plan["url"].startswith(
                "https://dev.azure.com/org/My%20Project/_apis/git/repositories/repo/pullRequests/12?"):
            fail("PR description preview must show the present text and the exact target")
        digest = plan["preconditions"]["expected_sha256"]
        if "--expected-sha256" not in run(*change, "--confirm")[1] or writes:
            fail("PR description was confirmed without the previewed hash")
        pull["description"] = "someone edited this"
        if "STALE_DESCRIPTION" not in run(*change, "--confirm", "--expected-sha256", digest)[1] or writes:
            fail("PR description edited since the preview was overwritten")
        pull["description"] = "old\r\n\r\nby hand"
        for failure, wanted in (("rejected", "rejected"), ("unknown", "uncertain"), ("late", "present-after-uncertain-write")):
            code, result = run(*change, "--confirm", "--expected-sha256", digest)
            if result["result"] != wanted or (code == 0) != (failure == "late") or "no permission" not in result["message"]:
                fail(f"PR description write that ended {failure} was reported as {result}")
        failure = None
        writes.clear()
        if run(*change)[1]["result"] != "unchanged" or writes:
            fail("unchanged PR description must not be written")
        pull["description"] = "old"
        digest = run(*change)[1]["preconditions"]["expected_sha256"]
        code, result = run(*change, "--confirm", "--expected-sha256", digest)
        if (code, result["result"], len(writes)) != (0, "updated", 1) or set(writes[0][3]) != {"description"}:
            fail("PR description update must send the description only, once")
        for present, wanted in (({"status": "completed"}, "not active"), ({"description": "Bearer abcdef.0123456789"}, "credential"),
                                ({"description": "Bearer abc.def"}, "credential")):
            saved = dict(pull)
            pull.update(present)
            if wanted not in run(*change)[1]:
                fail(f"PR update must stop for {present}")
            pull.update(saved)
        for secret in ("curl -H 'Authorization: Bearer abcdef.0123456789'", "Bearer abc.def", "Bearer s3cr3t", "bearer aGVsbG8gd29ybGQ=",
                       "ghp_abcdefghijklmnop", "key dummy-pat-value"):
            text.write_text(secret, encoding="utf-8")
            message = run(*change)[1]
            if "credential" not in message or secret.split()[-1].strip("'") in message:
                fail(f"a credential in the new PR description was shown or accepted: {message}")
        for harmless in ("Uses a Bearer token now.", "Bearer Authentifizierung ergänzt", "Bearer authentication/authorization", "Bearer OAuth2.0",
                         "Bearer access_token", "Bearer AuthenticationHandler", "Bearer\n--------", "Bearer <token>"):
            text.write_text(harmless, encoding="utf-8")
            if run(*change)[0] != 0:
                fail(f"text that only mentions a bearer token was refused: {harmless}")
        saved = dict(pull)
        text.write_text("new text", encoding="utf-8")
        for value in ("supersecret", "a1b2c", "Authentifizierung"):
            pull["description"] = f"Uses Bearer {value} here"
            code, plan = run(*change)
            if code != 0 or plan["current"]["description"] != "Uses Bearer [REDACTED] here" or value in json.dumps(plan):
                fail(f"the preview must hide what follows Bearer in the present description: {plan}")
        text.write_text("new text\n\nUses Bearer [REDACTED] here", encoding="utf-8")
        if "placeholder" not in run(*change)[1]:
            fail("the preview's placeholder must not become part of the description")
        pull["description"] = "Logs now show Bearer [REDACTED]"
        if run(*change)[0] != 0:
            fail("a placeholder that the present description really contains may stay")
        pull.update(saved)
        text.write_text(" \n", encoding="utf-8")
        if "is empty" not in run(*change)[1]:
            fail("PR description must not be blanked")
        writes.clear()
        if run("--work-item-id", "7", "--confirm")[1]["result"] != "unchanged" or writes:
            fail("existing work item link must not be written again")
        plan = run("--work-item-id", "456")[1]
        if writes or plan["current"]["linked_work_items"] != [7] or plan["url"].split("?")[0] != "https://dev.azure.com/org/_apis/wit/workitems/456":
            fail(f"work item link preview is wrong: {plan}")
        code, result = run("--work-item-id", "456", "--confirm")
        if (code, result["result"]) != (0, "updated") or writes != [("PATCH", "application/json-patch+json", plan["url"], plan["body"])]:
            fail("work item link differs from the preview")
        if plan["body"][0]["value"]["url"] != f"vstfs:///Git/PullRequestId/{guid}%2F{guid}%2F12":
            fail("work item link has the wrong artifact ID")
    passed("PR update changes only the approved description or link and reports the read-back")


def check_build_status() -> None:
    """Only builds of the reviewed commit count, whether they built it or its merge."""
    import _ado_lib
    spec = importlib.util.spec_from_file_location("build_status", SCRIPTS_DIR / "fetch-build-status.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sha = {name: name * 40 for name in "abcdef"}
    # c and d merge a and b into the target. b follows a on the source branch, so a is its parent too.
    merges = {sha["c"]: [sha["f"], sha["a"]], sha["d"]: [sha["f"], sha["b"]], sha["b"]: [sha["a"]]}

    def build(number, pipeline, version, result):
        return {"id": number, "definition": {"id": pipeline, "name": f"p{pipeline}"}, "status": "completed", "result": result,
                "sourceVersion": version, "finishTime": f"2026-10-0{number}T00:00:00Z"}

    branches = {"refs/pull/12/merge": [build(1, 1, sha["d"], "failed"), build(2, 1, sha["c"], "failed"), build(4, 1, sha["c"], "succeeded"),
                                       build(5, 3, sha["e"], "succeeded")],
                "refs/heads/feat/a": [build(3, 2, sha["a"], "partiallySucceeded"), build(6, 2, sha["b"], "succeeded")]}
    for name, found in branches.items():
        for item in found:
            item["sourceBranch"] = name
    denied, urls = None, []

    def fake_get(url, **_):
        urls.append(url)
        if denied and denied in url:
            raise _ado_lib.AdoRequestError("MISSING_AUTH", "fetch", "denied", http_status=403)
        path, query = urlsplit(url).path, parse_qs(urlsplit(url).query)
        if path.endswith("/pullRequests/12"):
            return {"pullRequestId": 12, "sourceRefName": "refs/heads/feat/a", "repository": {"id": "repo-guid"}}
        if path.endswith("/_apis/build/builds"):
            if query["repositoryId"] != ["repo-guid"] or query["repositoryType"] != ["TfsGit"]:
                fail("builds of other repositories must be excluded")
            return {"value": branches[query["branchName"][0]]}
        if "/commits/" in path:
            version = path.rsplit("/", 1)[1]
            if version not in merges:
                raise _ado_lib.AdoRequestError("FETCH_FAILED", "fetch", "gone", http_status=404)
            return {"parents": merges[version]}
        return {"records": [{"type": "Job", "name": "job", "result": "succeeded"},
                            {"type": "Task", "name": "Run tests", "result": "succeededWithIssues", "startTime": "2"},
                            {"type": "Task", "name": "Checkout", "result": "succeeded", "startTime": "1"}]}

    def run(*argv):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["fetch-build-status.py", "--pull-request-url",
                                        "https://dev.azure.com/org/My%20Project/_git/repo/pullrequest/12", *argv]), \
             patch.object(_ado_lib, "http_get_json", fake_get), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = module.main()
            except SystemExit as exc:
                code = exc.code
        return code, json.loads(out.getvalue()) if out.getvalue() else err.getvalue()

    code, report = run("--commit", sha["a"].upper())
    seen = [(item["id"], item["pipeline"], item["result"]) for item in report["builds"]]
    if code != 0 or seen != [(4, "p1", "succeeded"), (3, "p2", "partiallySucceeded")]:
        fail(f"wrong builds for the reviewed commit: {report}")
    if report["builds"][0]["steps"] != [{"name": "Checkout", "result": "succeeded"}, {"name": "Run tests", "result": "succeededWithIssues"}]:
        fail(f"build steps are wrong: {report['builds'][0]['steps']}")
    if any(" " in url or not url.startswith("https://dev.azure.com/org/My%20Project/_apis/") for url in urls):
        fail("build lookup left the PR's project or sent an unencoded URL")
    if run("--commit", "1" * 40)[1]["builds"] != []:
        fail("a commit without a build must give an empty list")
    if "PARSE_FAILED" not in run("--commit", "abc123")[1]:
        fail("a short commit ID must be refused")
    denied = "/_apis/build/"
    code, message = run("--commit", sha["a"])
    if code == 0 or "Build: Read" not in message:
        fail(f"a PAT without build access must be named: {message}")
    passed("build lookup returns the newest build per pipeline for exactly one commit")


def main() -> None:
    for script in [
        "ensure-env.py",
        "parse-pr-url.py",
        "parse-git-remote.py",
        "find-pull-request.py",
        "normalize-work-item.py",
        "emit-handoff.py",
        "validate-handoff.py",
        "_ado_lib.py",
        "create-work-item.py",
        "create-work-item-comment.py",
        "create-pull-request.py",
        "update-pull-request.py",
        "create-pr-comment.py",
        "set-pr-thread-status.py",
        "_pr_threads.py",
        "format-work-item-mention.py",
        "resolve-ado-user.py",
        "fetch-work-item.py",
        "fetch-pr-comments.py",
        "fetch-build-status.py",
        "generate-handoff.py",
    ]:
        if not (SCRIPTS_DIR / script).is_file():
            fail(f"missing {script}")
    passed("required local scripts exist")

    check_dry_run_goldens()
    check_pull_request_answer()
    check_outgoing_text()
    check_pull_request_update()
    check_build_status()
    expect_fail_with(run_script("ensure-env.py"), "MISSING_AUTH", "missing PAT accepted")
    expect_ok(run_script("ensure-env.py", env={**NO_PAT_ENV, "AZURE_DEVOPS_PAT": "dummy"}), "PAT rejected")
    explicit_url = "https://dev.azure.com/org/My%20Project/_git/repo%20one/pullrequest/123"
    stale = dict(NO_PAT_ENV, ADO_PROJECT="Other", ADO_REPOSITORY_ID="wrong", ADO_PULL_REQUEST_ID="999",
                 ADO_ORGANIZATION="old")
    comment = run_script("create-pr-comment.py", "--pull-request-url", explicit_url, "--content", "ok", env=stale)
    expect_ok(comment, "escaped PR URL")
    expected = "https://dev.azure.com/org/My%20Project/_apis/git/repositories/repo%20one/pullRequests/123/threads"
    if json.loads(comment.stdout)["url"].split("?")[0] != expected:
        fail("environment changed the URL target")
    short = "https://dev.azure.com/acme/_git/shop%20api/pullrequest/12?view=files"
    parsed = run_script("parse-pr-url.py", short)
    expect_ok(parsed, "short PR URL")
    if json.loads(parsed.stdout) != dict(organization="acme", project="shop api", repository_id="shop api",
                                         pull_request_id=12):
        fail("short URL must infer the decoded repository as project")
    preview = run_script("create-pr-comment.py", "--pull-request-url", short, "--content", "ok", env=stale)
    expect_ok(preview, "short PR URL preview")
    if json.loads(preview.stdout)["url"].split("?")[0] != (
            "https://dev.azure.com/acme/shop%20api/_apis/git/repositories/shop%20api/pullRequests/12/threads"):
        fail("short PR URL changed identity or encoding")
    for bad in ("..", "x%2Fy", "%252F", "x%3Fy", ""):
        if run_script("parse-pr-url.py", short.replace("shop%20api", bad)).returncode == 0:
            fail("unsafe short URL accepted")
    passed("short PR links preserve identity, encoding and path validation")
    full = dict(organization="acme", project="My Project", repository_id="shop", pull_request_id=12)
    for url, identity in (
        ("https://dev.azure.com/acme/My%20Project/_git/shop/pullrequest/12/", full),
        ("https://dev.azure.com/acme/My%20Project/_git/shop/pullrequest/12#1700000000", full),
        ("https://dev.azure.com/acme/My%20Project/_git/shop/pullRequest/12/?_a=files#note", full),
        ("https://ada@dev.azure.com/acme/My%20Project/_git/shop/pullrequest/12", full),
        ("https://acme.visualstudio.com/My%20Project/_git/shop/pullrequest/12?_a=overview", full),
        ("https://acme.visualstudio.com/DefaultCollection/My%20Project/_git/shop/pullrequest/12", full),
        ("https://acme.visualstudio.com/_git/shop/pullrequest/12", {**full, "project": "shop"}),
        ("https://acme.visualstudio.com/DefaultCollection/_git/shop/pullrequest/12", {**full, "project": "shop"}),
    ):
        parsed = run_script("parse-pr-url.py", url)
        expect_ok(parsed, f"PR URL form rejected: {url}")
        if json.loads(parsed.stdout) != identity:
            fail(f"PR URL parsed to the wrong target: {url} {parsed.stdout}")
    for url in (
        "https://ada:hunter2secret@dev.azure.com/acme/p/_git/shop/pullrequest/12",
        "https://dev.azure.com@evil.example/acme/p/_git/shop/pullrequest/12",
        "https://acme.visualstudio.com.evil.example/p/_git/shop/pullrequest/12",
        "https://a.b.visualstudio.com/p/_git/shop/pullrequest/12",
        "http://dev.azure.com/acme/p/_git/shop/pullrequest/12",
        "https://dev.azure.com/acme/p/_git/shop/pullrequest/12/files",
        "https://dev.azure.com/acme/p/_git/shop/pullrequest/12x",
    ):
        rejected = run_script("parse-pr-url.py", url)
        expect_fail_with(rejected, "INVALID_PR_URL", f"PR URL form accepted: {url}")
        if "hunter2secret" in rejected.stdout + rejected.stderr:
            fail("the PR URL parser echoed a password")
    passed("PR URLs with a legacy host, user name, trailing slash or fragment name the same target")
    reply = ["create-pr-comment.py", "--pull-request-url", explicit_url, "--content", "ok"]
    expect_ok(run_script(*reply, "--mode", "reply", "--thread-id", "3", env=stale), "plain reply rejected")
    for extra in (["--file-path", "/src/a.ts"], ["--line", "4"], ["--side", "right"]):
        expect_fail_with(run_script(*reply, "--mode", "reply", "--thread-id", "3", *extra, env=stale),
                         "only valid with --mode thread", f"reply accepted {extra[0]}")
    expect_fail_with(run_script(*reply, "--line", "4", env=stale), "--line requires --file-path",
                     "a line without a file became a general comment")
    passed("position options are refused where they would be ignored")
    expect_fail_with(run_script("create-pr-comment.py", "--repository-id", "repo/../other", "--content", "ok",
                                env=stale), "MISSING_INPUT", "path traversal accepted")
    expect_fail_with(run_script("create-pr-comment.py", "--content", "ok", "--pull-request-url", "", env=stale),
                     "PARSE_FAILED", "empty URL fell back to environment")
    expect_fail_with(run_script("create-pr-comment.py", "--pull-request-url", explicit_url,
                                "--pull-request-url", explicit_url, "--content", "ok", env=stale),
                     "PARSE_FAILED", "ambiguous URL accepted")
    pr = ["--source-branch", "feature", "--title", "Test"]
    expect_fail_with(run_script("create-pull-request.py", *pr, env=stale), "--target-branch", "implicit target")
    pr += ["--target-branch", "dev", "--draft", "--work-item-id"]
    expect_fail_with(run_script("create-pull-request.py", *pr, "0", env=stale), "PARSE_FAILED", "invalid link")
    result = run_script("create-pull-request.py", *pr, "42", env=stale)
    expect_ok(result, "draft creation preview")
    body = json.loads(result.stdout)["body"]
    if body.get("isDraft") is not True or body.get("workItemRefs") != [{"id": "42"}] or body["targetRefName"] != "refs/heads/dev":
        fail("incorrect linked draft")
    passed("auth, URL precedence, segment validation and linked drafts")
    thread_tests = subprocess.run(
        [sys.executable, "-B", str(SKILL_DIR / "tests" / "test-pr-thread-status.py")],
        capture_output=True, text=True, env=NO_PAT_ENV, timeout=SCRIPT_TIMEOUT_SECONDS,
    )
    expect_ok(thread_tests, "focused PR thread snapshot/status regressions failed")
    passed("focused PR thread snapshot/status regressions")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        for example in sorted(EXAMPLES_DIR.glob("*.json")):
            result = run_validator(example.read_text(encoding="utf-8"))
            expect_ok(result, f"schema-valid example {example.name} rejected")
            passed(f"schema-valid example {example.name}")

        parsed = run_script(
            "parse-pr-url.py",
            "https://dev.azure.com/example-org/example-project/_git/example-repo/pullrequest/123",
        )
        expect_ok(parsed, "parse-pr-url failed on a valid URL")
        identifiers = json.loads(parsed.stdout)
        if identifiers["organization"] != "example-org":
            fail("PR URL organization parse failed")
        if identifiers["project"] != "example-project":
            fail("PR URL project parse failed")
        if identifiers["repository_id"] != "example-repo":
            fail("PR URL repository parse failed")
        if identifiers["pull_request_id"] != 123:
            fail("PR URL id parse failed")
        passed("PR URL parsing is deterministic")

        invalid = run_script("parse-pr-url.py", "https://github.com/org/repo/pull/1")
        expect_fail_with(
            invalid,
            "code: INVALID_PR_URL",
            "invalid PR URL unexpectedly succeeded",
        )
        passed("invalid PR URLs produce blocker output")

        malformed_with_identifiers = run_script(
            "fetch-pr-comments.py",
            "--pull-request-url", "https://github.com/org/repo/pull/1",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--pull-request-id", "123",
        )
        expect_fail_with(
            malformed_with_identifiers,
            "code: INVALID_PR_URL",
            "malformed PR URL was ignored in favor of explicit identifiers",
        )
        passed("malformed PR URL is rejected even with explicit identifiers")

        work_item_raw = {
            "id": 1234,
            "comments": [
                {
                    "id": 9,
                    "text": "<p>Steps tried: <b>restart</b></p>",
                    "createdBy": {"displayName": "Test Author"},
                    "createdDate": "2026-10-01T12:00:00Z",
                    "modifiedDate": "2026-10-02T12:00:00Z",
                }
            ],
            "updates": [
                {
                    "id": 11,
                    "rev": 2,
                    "revisedBy": {"displayName": "Casey Smith"},
                    "revisedDate": "2026-10-01T12:00:00Z",
                    "fields": {
                        "System.State": {"oldValue": "New", "newValue": "Active"},
                        "System.Description": {
                            "oldValue": "<p>Old text</p>",
                            "newValue": "<p>Updated text</p>",
                        },
                    },
                },
                {
                    "id": 12,
                    "rev": 2,
                    "revisedBy": {"displayName": "Casey Smith"},
                    "revisedDate": "2026-10-01T12:01:00Z",
                    "fields": {},
                },
                {
                    "id": 13,
                    "rev": 3,
                    "fields": {"System.Title": {"newValue": "New title"}},
                },
            ],
            "relations": [
                {
                    "rel": "System.LinkTypes.Related",
                    "url": "https://dev.azure.com/example-org/example-project/_apis/wit/workItems/5678",
                    "attributes": {"name": "Related"},
                },
                {
                    "rel": "System.LinkTypes.Hierarchy-Forward",
                    "url": "https://dev.azure.com/example-org/example-project/_apis/wit/workItems/6789",
                    "attributes": {"name": "Child"},
                },
            ],
            "fields": {
                "System.WorkItemType": "Bug",
                "System.Title": "Checkout supports discount codes",
                "System.Description": "<p>Add <b>discount</b> code support.</p>",
                "Microsoft.VSTS.Common.AcceptanceCriteria": "<ul><li>Apply valid code</li></ul>",
                "System.Tags": "checkout;discount",
                "System.State": "New",
            },
        }
        normalized = run_script(
            "normalize-work-item.py", stdin_text=json.dumps(work_item_raw)
        )
        expect_ok(normalized, "normalize-work-item failed on fixture")
        normalized_json = json.loads(normalized.stdout)
        if not isinstance(normalized_json["id"], int):
            fail("work_item.id must be numeric")
        if normalized_json["description"] != "Add discount code support.":
            fail("HTML description normalization failed")
        comment = normalized_json["comments"][0]
        if comment != {
            "id": 9,
            "author": "Test Author",
            "content": "Steps tried: restart",
            "created_date": "2026-10-01T12:00:00Z",
            "modified_date": "2026-10-02T12:00:00Z",
        }:
            fail("work-item comment fields were not normalized")
        history = normalized_json["history"]
        if len(history) != 3 or history[0]["revision"] != history[1]["revision"]:
            fail("work-item history must preserve distinct updates sharing a revision")
        if history[0]["changed_fields"] != [
            {"reference_name": "System.State", "old_value": "New", "new_value": "Active"},
            {"reference_name": "System.Description", "old_value": "Old text", "new_value": "Updated text"},
        ]:
            fail("work-item history changed fields were not normalized")
        if history[1]["changed_fields"] != []:
            fail("work-item history must preserve updates with no field changes")
        if "old_value" in history[2]["changed_fields"][0]:
            fail("missing historical old values must remain absent")
        related_work = normalized_json["related_work"]
        if len(related_work) != 1 or related_work[0]["rel"] != "System.LinkTypes.Related":
            fail("work-item related work must exclude other relation types")
        if normalized_json["links"] != [{
            "rel": "System.LinkTypes.Hierarchy-Forward",
            "url": "https://dev.azure.com/example-org/example-project/_apis/wit/workItems/6789",
            "attributes": {"name": "Child"},
        }]:
            fail("work-item links must keep every relation outside related work")
        if normalized_json["custom_fields"] != {}:
            fail("work item without custom fields must report none")
        passed("work item normalization keeps numeric id and strips HTML")

        custom = {"id": 7, "rev": 12, "fields": {
            "System.WorkItemType": "User Story", "System.Title": "Export", "System.Description": "Admins can export.",
            "Custom.Akzeptanzkriterien": "<div>Agents get a 403</div>", "Custom.5f0c": "Under 5 seconds",
            "Custom.AcceptanceCriteria": "Same text", "Microsoft.VSTS.Common.AcceptanceCriteria": "Same text",
            "WEF_1_Kanban.Column": "Doing", "Custom.Empty": " ", "Custom.Points": 3, "Custom.Owner": {"displayName": "A"}}}
        result = run_script("normalize-work-item.py", stdin_text=json.dumps(custom))
        expect_ok(result, "custom fields")
        if json.loads(result.stdout)["custom_fields"] != {
                "Custom.Akzeptanzkriterien": "Agents get a 403", "Custom.5f0c": "Under 5 seconds"}:
            fail(f"custom text fields were lost or duplicated: {result.stdout}")
        if json.loads(result.stdout)["revision"] != 12 or normalized_json["revision"] is not None:
            fail("work item revision must be the fetched rev, or null")
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
            json.dump({**json.loads(result.stdout), "acceptance_criteria": ""}, handle)
        try:
            result = run_script("emit-handoff.py", "--organization", "org", "--project", "project",
                                "--work-item-id", "7", "--work-item-file", handle.name)
        finally:
            os.unlink(handle.name)
        expect_ok(result, "handoff with custom fields")
        if json.loads(result.stdout)["work_item"]["revision"] != 12:
            fail("the handoff must carry the work item revision")
        if json.loads(result.stdout)["normalization"]["warnings"] != ["acceptance criteria missing; check work_item.custom_fields"]:
            fail("empty criteria field must point to the custom fields")
        passed("work item normalization keeps text from custom fields")

        repro = "Microsoft.VSTS.TCM.ReproSteps"
        name = "CustomerNotificationService.SendOrderConfirmation"
        text = f"Task<Result<Order>> and IReadOnlyList<OrderItem> in {name}"
        bug = {"id": 42, "fields": {"System.WorkItemType": "Bug", "System.Title": name, repro: text,
               "Custom.AcceptanceCriteria": '<tr><td>A</td><td>B</td></tr><a href="/abc">Link</a><img src="/pic">'},
               "multilineFieldsFormat": {repro: "markdown"}, "comments": [{"format": "Markdown", "text": text}],
               "updates": [{"fields": {repro: {"newValue": text}}}]}
        result = run_script("normalize-work-item.py", stdin_text=json.dumps(bug))
        expect_ok(result, "Markdown bug")
        item = json.loads(result.stdout)
        if any(value != text for value in (item["description"], item["repro_steps"], item["comments"][0]["content"],
                                           item["history"][0]["changed_fields"][0]["new_value"])):
            fail("Markdown or identifiers lost in normalization")
        if not all(part in item["acceptance_criteria"] for part in ("A\tB", "/abc", "![image](/pic)")):
            fail("HTML cell boundaries or link and image targets lost")
        bug_file = tmp_dir / "bug.json"
        bug_file.write_text(result.stdout, encoding="utf-8")
        result = run_script("emit-handoff.py", "--organization", "org", "--project", "project",
                            "--work-item-id", "42", "--work-item-file", str(bug_file))
        expect_ok(result, "bug handoff")
        if json.loads(result.stdout)["normalization"]["status"] != "pass":
            fail("bug with repro steps misreported as partial")
        passed("Markdown fields, comments, history, HTML targets and bug handoff")
        for raw in (text, "  `IReadOnlyList<OrderItem>`\n\n\n  &amp;\n",
                    "AZURE_DEVOPS_PAT and pat_helper", "Use List<T> with <Order> and a < b",
                    "Map<A> and Iterator<I> alongside Generic<Span> and List<Code>"):
            unmarked = {"fields": {"System.WorkItemType": "Bug", repro: raw, "Custom.AcceptanceCriteria": raw},
                        "comments": [{"text": raw}], "updates": [{"fields": {repro: {"oldValue": raw}}}]}
            result = run_script("normalize-work-item.py", stdin_text=json.dumps(unmarked))
            expect_ok(result, "unmarked rich text")
            item = json.loads(result.stdout)
            if any(value != raw for value in (item["description"], item["acceptance_criteria"], item["repro_steps"],
                                               item["comments"][0]["content"],
                                               item["history"][0]["changed_fields"][0]["old_value"])):
                fail("unmarked text changed during normalization")
        marked = {"fields": {"System.Description": "<b>literal</b>", "Custom.AcceptanceCriteria": "A &amp; B"},
                  "multilineFieldsFormat": {"System.Description": "Markdown", "Custom.AcceptanceCriteria": "HTML"},
                  "comments": [{"text": "<DIV>Click <i>here</i></DIV>"}, {"text": "Bearer abc.def"},
                               {"text": "Task<Result<Order>><br>use Map<A>"}]}
        result = run_script("normalize-work-item.py", stdin_text=json.dumps(marked))
        expect_ok(result, "explicit and inferred formats")
        item = json.loads(result.stdout)
        if (item["description"], item["acceptance_criteria"], *(c["content"] for c in item["comments"])) != (
                "<b>literal</b>", "A & B", "Click here", "Bearer [REDACTED]", "Task<Result<Order>>\nuse Map<A>"):
            fail("format precedence or credential filtering lost")
        passed("unmarked Markdown, explicit formats and inferred HTML")

        bad_example = json.loads(
            (EXAMPLES_DIR / "work-item-only.json").read_text(encoding="utf-8")
        )
        bad_example["work_item"]["id"] = "1234"
        rejected = run_validator(json.dumps(bad_example))
        expect_fail_with(
            rejected,
            "stage: emit",
            "schema accepted string work_item.id",
        )
        passed("schema rejects stringified work_item.id")
        bad_path = json.loads((EXAMPLES_DIR / "work-item-only.json").read_text(encoding="utf-8"))
        bad_path["source"]["repository_id"] = "repo/with-traversal"
        rejected_path = run_validator(json.dumps(bad_path))
        expect_fail_with(rejected_path, "pattern", "schema accepted unsafe repository identifier")
        passed("schema rejects unsafe repository identifiers")

        work_item_file = tmp_dir / "work-item-normalized.json"
        work_item_file.write_text(normalized.stdout, encoding="utf-8")
        handoff = run_script(
            "emit-handoff.py",
            "--mode", "work-item",
            "--organization", "example-org",
            "--project", "example-project",
            "--work-item-id", "1234",
            "--work-item-file", str(work_item_file),
        )
        expect_ok(handoff, "emit-handoff work-item mode failed")
        handoff_json = json.loads(handoff.stdout)
        validated = run_validator(handoff.stdout)
        expect_ok(validated, "emitted work-item handoff failed schema validation")
        if not isinstance(handoff_json["source"]["work_item_id"], int):
            fail("source.work_item_id must be numeric")
        if not isinstance(handoff_json["work_item"]["id"], int):
            fail("emitted work_item.id must be numeric")
        passed("emit path validates schema and preserves numeric ids")


        mention = run_script(
            "format-work-item-mention.py",
            "--mention-id", "aad.1234",
            "--display-name", "Ada Lovelace",
        )
        expect_ok(mention, "mention helper failed")
        if mention.stdout.rstrip("\n") != '<a href="#" data-vss-mention="version:2.0,{aad.1234}">@Ada Lovelace</a>':
            fail("mention helper markup output mismatch")
        passed("mention helper emits deterministic markup")


        wi_plan = run_script(
            "create-work-item.py",
            "--organization", "example-org",
            "--project", "example-project",
            "--type", "Bug",
            "--title", "Bug title",
            "--description", "Bug description", "--markdown",
        )
        expect_ok(wi_plan, "create-work-item dry-run failed")
        wi_plan_json = json.loads(wi_plan.stdout)
        if wi_plan_json["dry_run"] is not True:
            fail("work-item dry-run did not mark dry_run=true")
        if wi_plan_json["method"] != "POST":
            fail("work-item dry-run method must be POST")
        if wi_plan_json["body"][0]["path"] != "/fields/System.Title":
            fail("work-item dry-run missing title patch")
        bug_fields = {operation["path"]: operation["value"] for operation in wi_plan_json["body"]}
        if bug_fields.get("/fields/Microsoft.VSTS.TCM.ReproSteps") != "Bug description":
            fail("Bug description must populate repro steps")
        if bug_fields.get("/multilineFieldsFormat/Microsoft.VSTS.TCM.ReproSteps") != "Markdown":
            fail("Markdown format missing for bug repro steps")
        if "/fields/System.Description" in bug_fields:
            fail("Bug description must not populate System.Description")
        task_plan = run_script(
            "create-work-item.py",
            "--organization", "example-org",
            "--project", "example-project",
            "--type", "Task",
            "--title", "Task title",
            "--description", "Task description",
        )
        expect_ok(task_plan, "create-work-item Task dry-run failed")
        task_fields = {operation["path"]: operation["value"] for operation in json.loads(task_plan.stdout)["body"]}
        if task_fields.get("/fields/System.Description") != "Task description":
            fail("Task description must populate System.Description")
        if "/fields/Microsoft.VSTS.TCM.ReproSteps" in task_fields:
            fail("Task description must not populate repro steps")
        passed("create-work-item dry-run produces deterministic action plan")

        pr_plan = run_script(
            "create-pull-request.py",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--source-branch", "feature/demo",
            "--target-branch", "main",
            "--title", "PR title",
            "--description", "PR description",
        )
        expect_ok(pr_plan, "create-pull-request dry-run failed")
        pr_plan_json = json.loads(pr_plan.stdout)
        if pr_plan_json["dry_run"] is not True:
            fail("pull-request dry-run did not mark dry_run=true")
        if pr_plan_json["body"]["sourceRefName"] != "refs/heads/feature/demo":
            fail("pull-request dry-run did not normalize source branch")
        passed("create-pull-request dry-run produces deterministic action plan")
        sized = ["--organization", "o", "--project", "p", "--repository-id", "r", "--source-branch", "a",
                 "--target-branch", "b", "--title", "t", "--description"]
        expect_ok(run_script("create-pull-request.py", *sized, "x" * 4000), "longest allowed PR description")
        expect_fail_with(run_script("create-pull-request.py", *sized, "x" * 3999 + "\U0001F600"),
                         "has 4001 characters", "PR description over the limit passed the preview")
        passed("PR preview enforces the description limit")
        with tempfile.TemporaryDirectory() as folder:
            text = Path(folder) / "body.md"
            text.write_text("Runs `echo no` and $(echo no)\n\n\"Größe\" isn't $HOME\n", encoding="utf-8")
            result = run_script("create-pull-request.py", *sized[:-1], "--description-file", str(text))
            expect_ok(result, "PR description from a file")
            if json.loads(result.stdout)["body"]["description"] != "Runs `echo no` and $(echo no)\n\n\"Größe\" isn't $HOME":
                fail("PR description file was changed")
            text.write_text("x" * 4001, encoding="utf-8")
            expect_fail_with(run_script("create-pull-request.py", *sized[:-1], "--description-file", str(text)),
                             "has 4001 characters", "PR description file over the limit passed the preview")
            expect_fail_with(run_script("create-pull-request.py", *sized[:-1], "--description-file", folder),
                             "can't be read", "unreadable PR description file")
        passed("PR preview reads the description from a file unchanged")

        wi_comment_plan = run_script(
            "create-work-item-comment.py",
            "--organization", "example-org",
            "--project", "example-project",
            "--work-item-id", "456",
            "--text", "<p>Looks good</p>",
        )
        expect_ok(wi_comment_plan, "create-work-item-comment dry-run failed")
        wi_comment_json = json.loads(wi_comment_plan.stdout)
        if wi_comment_json["dry_run"] is not True:
            fail("work-item comment dry-run did not mark dry_run=true")
        if wi_comment_json["method"] != "POST":
            fail("work-item comment dry-run method must be POST")
        if wi_comment_json["body"]["text"] != "<p>Looks good</p>":
            fail("work-item comment dry-run body text mismatch")
        passed("create-work-item-comment dry-run produces deterministic action plan")

        comment_plan = run_script(
            "create-pr-comment.py",
            "--mode", "thread",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--pull-request-id", "123",
            "--content", "Review comment",
            "--file-path", "/src/order.ts",
            "--line", "42",
        )
        expect_ok(comment_plan, "create-pr-comment dry-run failed")
        comment_json = json.loads(comment_plan.stdout)
        if comment_json["dry_run"] is not True:
            fail("PR comment dry-run did not mark dry_run=true")
        if comment_json["body"]["threadContext"]["filePath"] != "/src/order.ts":
            fail("PR comment dry-run missing inline file path")
        if comment_json["body"]["threadContext"]["rightFileStart"]["line"] != 42:
            fail("PR comment dry-run wrong start line")
        if comment_json["body"]["threadContext"]["rightFileEnd"]["line"] != 42:
            fail("PR comment dry-run end line should default to start line")
        passed("create-pr-comment dry-run produces deterministic inline action plan")

        range_plan = run_script(
            "create-pr-comment.py",
            "--mode", "thread",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--pull-request-id", "123",
            "--content", "Range comment",
            "--file-path", "src/order.ts",
            "--line", "10",
            "--end-line", "20",
        )
        expect_ok(range_plan, "create-pr-comment range dry-run failed")
        range_json = json.loads(range_plan.stdout)
        if range_json["dry_run"] is not True:
            fail("PR comment range dry-run did not mark dry_run=true")
        if range_json["body"]["threadContext"]["filePath"] != "/src/order.ts":
            fail("PR comment range dry-run did not normalize file path to repo-root format")
        if range_json["body"]["threadContext"]["rightFileStart"]["line"] != 10:
            fail("PR comment range dry-run wrong start line")
        if range_json["body"]["threadContext"]["rightFileEnd"]["line"] != 20:
            fail("PR comment range dry-run wrong end line")
        passed("create-pr-comment dry-run produces deterministic multi-line range action plan")

        pr_comments_normalized = {
            "comments": [
                {
                    "thread_id": 1,
                    "comment_id": 1,
                    "parent_comment_id": 0,
                    "author": "Reviewer",
                    "author_id": "reviewer-id",
                    "author_unique_name": "reviewer@example.com",
                    "comment_type": "text",
                    "content": "Looks good",
                    "file_path": "/src/order.ts",
                    "side": "right",
                    "start_line": 10,
                    "end_line": 10,
                    "start_offset": 1,
                    "end_offset": 1,
                    "thread_status": "active",
                    "thread_is_deleted": False,
                    "comment_is_deleted": False,
                    "published_date": "2026-04-29T08:00:00Z",
                    "last_updated_date": "2026-04-29T08:00:00Z",
                }
            ],
            "pull_request": {
                "id": 123,
                "title": "Demo PR",
                "source_branch": "refs/heads/feature/demo",
                "target_branch": "refs/heads/main",
                "status": "active",
                "creation_date": "2026-04-29T08:00:00Z",
                "closed_date": None,
                "created_by": {
                    "id": "author-id",
                    "display_name": "Author",
                    "unique_name": "author@example.com",
                },
                "is_draft": False,
            },
            "linked_work_items": [
                {
                    "id": 456,
                    "title": "Demo work item",
                    "type": "User Story",
                    "state": "Active",
                    "url": "https://dev.azure.com/example-org/example-project/_apis/wit/workItems/456",
                }
            ],
        }
        pr_comments_file = tmp_dir / "pr-comments-normalized.json"
        pr_comments_file.write_text(json.dumps(pr_comments_normalized), encoding="utf-8")

        pr_handoff = run_script(
            "emit-handoff.py",
            "--mode", "pr-comments",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--pull-request-id", "123",
            "--pr-comments-file", str(pr_comments_file),
        )
        expect_ok(pr_handoff, "emit-handoff pr-comments mode failed")
        pr_handoff_json = json.loads(pr_handoff.stdout)
        validated_pr = run_validator(pr_handoff.stdout)
        expect_ok(validated_pr, "emitted pr-comments handoff failed schema validation")
        legacy_handoff = json.loads(pr_handoff.stdout)
        for key in ("author_id", "author_unique_name", "comment_type"):
            legacy_handoff["pr_comments"][0].pop(key)
        legacy_handoff["pull_request"].pop("created_by")
        legacy_handoff["pull_request"].pop("is_draft")
        expect_ok(run_validator(json.dumps(legacy_handoff)), "legacy PR handoff without optional metadata was rejected")
        if pr_handoff_json["pr_comments"][0]["author_id"] != "reviewer-id" or pr_handoff_json["pr_comments"][0]["comment_type"] != "text":
            fail("handoff omitted optional PR comment metadata")
        if pr_handoff_json["pull_request"]["created_by"]["id"] != "author-id" or pr_handoff_json["pull_request"]["is_draft"] is not False:
            fail("handoff omitted optional PR creator or draft metadata")
        if pr_handoff_json["pull_request"]["source_branch"] != "refs/heads/feature/demo":
            fail("handoff missing pull_request.source_branch")
        if pr_handoff_json["pull_request"]["target_branch"] != "refs/heads/main":
            fail("handoff missing pull_request.target_branch")
        if pr_handoff_json["linked_work_items"][0]["id"] != 456:
            fail("handoff missing linked work item details")
        passed("emit path includes PR branch metadata and linked work item details")

        base_comment_args = [
            "--mode", "thread",
            "--organization", "example-org",
            "--project", "example-project",
            "--repository-id", "example-repo",
            "--pull-request-id", "123",
            "--content", "x",
        ]

        inverted = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "src/order.ts", "--line", "20", "--end-line", "10",
        )
        expect_fail_with(
            inverted,
            "end-line must be greater than or equal to",
            "end-line < line unexpectedly succeeded",
        )
        passed("create-pr-comment rejects end-line less than line")

        endline_no_file = run_script(
            "create-pr-comment.py", *base_comment_args, "--end-line", "5",
        )
        expect_fail_with(
            endline_no_file,
            "end-line requires --file-path",
            "--end-line without --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects --end-line without --file-path")

        root_only = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "/", "--line", "1",
        )
        expect_fail_with(
            root_only,
            "must include a file path under the repository root",
            "root-only --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects root-only file paths")

        traversal = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "/src/../payload.txt", "--line", "1",
        )
        expect_fail_with(
            traversal,
            "must stay within the repository root",
            "path traversal --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects file paths with traversal segments")

        trailing_traversal = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "/src/..", "--line", "1",
        )
        expect_fail_with(
            trailing_traversal,
            "must stay within the repository root",
            "trailing path traversal --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects trailing traversal segments")

        unc_path = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "\\\\server\\share\\file.ts", "--line", "1",
        )
        expect_fail_with(
            unc_path,
            "must be repo-root-relative and start with",
            "UNC absolute --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects UNC absolute file paths")

        drive_path = run_script(
            "create-pr-comment.py", *base_comment_args,
            "--file-path", "C:\\repo\\file.ts", "--line", "1",
        )
        expect_fail_with(
            drive_path,
            "must be repo-root-relative and start with",
            "Windows drive --file-path unexpectedly succeeded",
        )
        passed("create-pr-comment rejects Windows drive absolute file paths")

        write_without_pat = run_script(
            "create-work-item.py",
            "--organization", "example-org",
            "--project", "example-project",
            "--type", "Bug",
            "--title", "Bug title",
            "--confirm",
            env=NO_PAT_ENV,
        )
        expect_fail_with(
            write_without_pat,
            "code: MISSING_AUTH",
            "write execution without PAT unexpectedly succeeded",
        )
        import _ado_lib as ado_lib
        class _Response:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return b"{}"
        class _Opener:
            def __init__(self): self.calls = 0
            def open(self, request, timeout):
                self.calls += 1
                if request.method == "POST":
                    raise urllib.error.URLError("ambiguous")
                if self.calls == 1:
                    raise urllib.error.URLError("transient")
                return _Response()
        import urllib.error
        opener = _Opener()
        old_opener, old_pat, old_sleep = ado_lib._HTTP_OPENER, ado_lib.require_pat, ado_lib.time.sleep
        ado_lib._HTTP_OPENER = opener
        ado_lib.require_pat = lambda: "test-current-pat"
        ado_lib.time.sleep = lambda _: None
        try:
            ado_lib.http_get_json("https://dev.azure.com/org/project/_apis/test", label="test", error_code="FETCH_FAILED", error_message="failed", error_recovery="retry")
            if opener.calls != 2:
                fail("GET retry did not retry transient transport failure")
            post_before = opener.calls
            try:
                ado_lib.http_write_json("POST", "application/json", "https://dev.azure.com/org/project/_apis/test", b"{}", label="test")
            except SystemExit:
                pass
            else:
                fail("ambiguous POST transport failure unexpectedly succeeded")
            if opener.calls - post_before != 1:
                fail("ambiguous POST transport failure was replayed")
            class _Rejecting:
                def __init__(self, status, body): self.status, self.body = status, body
                def open(self, request, timeout):
                    raise urllib.error.HTTPError(request.full_url, self.status, "test", {}, io.BytesIO(self.body))
            for status, body, wanted, unwanted in (
                    (400, b'{"message": "Description too\\n long: Bearer abc.def"}', "(HTTP 400). Description too long: Bearer [REDACTED]", "unknown"),
                    (409, b"<html>", "The server gave no readable reason.", "unknown"),
                    (403, b'{"message": "TF401027: You need the Git PullRequestContribute permission"}', "PullRequestContribute permission Nothing was written. Provide a PAT", "unknown"),
                    (500, b'{"message": "late failure"}', "Outcome is unknown", "Nothing was written")):
                ado_lib._HTTP_OPENER = _Rejecting(status, body)
                captured = io.StringIO()
                try:
                    with contextlib.redirect_stderr(captured):
                        ado_lib.http_write_json("POST", "application/json", "https://dev.azure.com/org/project/_apis/test", b"{}", label="test")
                except SystemExit:
                    pass
                if wanted not in captured.getvalue() or unwanted in captured.getvalue():
                    fail(f"HTTP {status} write failure was reported wrongly: {captured.getvalue()}")
            for body in (b"<html>Sign in</html>", b"", b"[]"):
                class _Answer(_Response):
                    def read(self, body=body): return body
                ado_lib._HTTP_OPENER = type("_Answering", (), {"open": lambda self, request, timeout: _Answer()})()
                captured = io.StringIO()
                try:
                    with contextlib.redirect_stderr(captured):
                        ado_lib.http_write_json("POST", "application/json", "https://dev.azure.com/org/project/_apis/test", b"{}", label="test")
                    fail(f"{body!r} was accepted as the result of a write")
                except SystemExit:
                    pass
                if "Outcome is unknown" not in captured.getvalue():
                    fail("a write without a usable answer must be reported as unknown")
        finally:
            ado_lib._HTTP_OPENER, ado_lib.require_pat, ado_lib.time.sleep = old_opener, old_pat, old_sleep
        passed("mocked GET retry, rejected writes and non-replayed ambiguous POST transport paths")
        os.environ["AZURE_DEVOPS_PAT"] = "test-current-pat"
        redacted = ado_lib.redact_value({"title": "test-current-pat", "nested": ["Bearer abc.def"]})
        if redacted["title"] != "[REDACTED]" or "[REDACTED]" not in redacted["nested"][0]:
            fail("recursive credential redaction regression")
        passed("recursive current PAT and bearer redaction")
        old_pat = os.environ.get("AZURE_DEVOPS_PAT")
        os.environ["AZURE_DEVOPS_PAT"] = "ordinary-current-pat"
        if ado_lib.redact_text("AZURE_DEVOPS_PAT=ordinary-current-pat or pat_helper") != (
                "AZURE_DEVOPS_PAT=[REDACTED] or pat_helper"):
            fail("redaction must hide the configured secret while preserving identifiers")
        for token in ("ghp_abc123", "github_pat_example_123", "eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhIn0.signature"):
            if ado_lib.redact_text(token) != "[REDACTED]":
                fail("token not redacted")
        old_format = "A" * 52
        new_format = "B" * 75 + "AZDO" + "C" * 5
        ordinary_84 = "D" * 84
        plain = ado_lib.redact_text(f"{old_format} {new_format} {ordinary_84} ordinary-identifier")
        if plain != f"[REDACTED] [REDACTED] {ordinary_84} ordinary-identifier":
            fail("plain Azure PAT format redaction regression")
        if old_pat is None:
            os.environ.pop("AZURE_DEVOPS_PAT", None)
        else:
            os.environ["AZURE_DEVOPS_PAT"] = old_pat
        passed("52- and 84-character Azure PAT redaction preserves ordinary identifiers")
        spec = importlib.util.spec_from_file_location("fetch_work_item_regression", SCRIPTS_DIR / "fetch-work-item.py")
        fetch_module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(fetch_module)
        responses = iter([
            {"id": 7, "fields": {}},
            {"value": []},
            {"comments": [{"id": 1, "text": "first"}], "continuationToken": "next"},
            {"comments": [{"id": 2, "text": "second"}]},
        ])
        requested_urls = []
        old_fetch = fetch_module.lib.http_get_json
        old_require = fetch_module.lib.require_pat
        def mock_work_item_get(url, *args, **kwargs):
            requested_urls.append(url)
            return next(responses)
        fetch_module.lib.http_get_json = mock_work_item_get
        fetch_module.lib.require_pat = lambda: "test"
        captured = io.StringIO()
        old_argv = sys.argv
        try:
            sys.argv = ["fetch-work-item.py", "org", "project name", "7"]
            with contextlib.redirect_stdout(captured):
                fetch_module.main()
        finally:
            sys.argv = old_argv
            fetch_module.lib.http_get_json = old_fetch
            fetch_module.lib.require_pat = old_require
        fetched = json.loads(captured.getvalue())
        if [item["id"] for item in fetched["comments"]] != [1, 2]:
            fail("work-item comment continuation pagination regression")
        if not requested_urls or any("/org/project%20name/" not in url for url in requested_urls):
            fail("work-item organization/project path segments were not safely encoded")
        passed("mocked work-item fetch preserves comment pagination and encodes path segments")

        for update_count, expected_skips in ((0, [0]), (200, [0, 200]), (401, [0, 200, 400])):
            update_history = [{"id": index} for index in range(1, update_count + 1)]
            seen_skips = []
            def paged_work_item_get(url, *args, **kwargs):
                parsed = urlsplit(url)
                if parsed.path.endswith("/updates"):
                    query = parse_qs(parsed.query)
                    if query.get("api-version") != [fetch_module.lib.API_VERSION] or query.get("$top") != ["200"]:
                        fail("work-item history request omitted its API version or page size")
                    if len(seen_skips) >= len(expected_skips) or query.get("$skip") != [str(expected_skips[len(seen_skips)])]:
                        fail("work-item history pagination repeated or skipped an offset")
                    offset = int(query["$skip"][0])
                    seen_skips.append(offset)
                    return {"value": update_history[offset:offset + 200]}
                if parsed.path.endswith("/comments"):
                    return {"comments": []}
                if parsed.path.endswith("/workitems/7"):
                    return {"id": 7, "fields": {}}
                fail(f"unexpected mocked work-item endpoint: {url}")

            fetch_module.lib.http_get_json = paged_work_item_get
            fetch_module.lib.require_pat = lambda: "test"
            captured = io.StringIO()
            try:
                sys.argv = ["fetch-work-item.py", "org", "project", "7"]
                with contextlib.redirect_stdout(captured):
                    fetch_module.main()
            finally:
                sys.argv = old_argv
                fetch_module.lib.http_get_json = old_fetch
                fetch_module.lib.require_pat = old_require
            fetched = json.loads(captured.getvalue())
            if seen_skips != expected_skips or [update["id"] for update in fetched["updates"]] != list(range(1, update_count + 1)):
                fail("work-item history pagination lost or duplicated updates")
        passed("mocked work-item history handles empty, exact-page, and multiple-page results")

        malformed = iter([{"id": 7, "fields": {}}, {"value": []}, {}])
        fetch_module.lib.http_get_json = lambda *args, **kwargs: next(malformed)
        try:
            sys.argv = ["fetch-work-item.py", "org", "project", "7"]
            fetch_module.main()
        except SystemExit:
            pass
        else:
            fail("malformed comments page was accepted as complete")
        finally:
            sys.argv = old_argv
            fetch_module.lib.http_get_json = old_fetch
        passed("mocked work-item fetch rejects malformed comments pages")
        gen_spec = importlib.util.spec_from_file_location("generate_handoff_regression", SCRIPTS_DIR / "generate-handoff.py")
        gen_module = importlib.util.module_from_spec(gen_spec)
        assert gen_spec.loader is not None
        gen_spec.loader.exec_module(gen_module)
        old_run = gen_module.subprocess.run
        emitted: list[dict] = []
        direction = "work"
        def fake_run(command, **kwargs):
            name = Path(command[1]).name
            if name == "fetch-work-item.py":
                if direction == "auth":
                    return subprocess.CompletedProcess(command, 1, stderr="BLOCKER:\ncode: MISSING_AUTH")
                if direction in {"pr", "both"}:
                    return subprocess.CompletedProcess(command, 1, stderr="ERROR: transient")
                kwargs["stdout"].write('{"id": 7, "fields": {"System.WorkItemType": "Task", "System.Title": "ok", "System.Description": "description"}}')
                return subprocess.CompletedProcess(command, 0, stderr="")
            if name == "normalize-work-item.py":
                return old_run(command, **kwargs)
            if name == "fetch-pr-comments.py":
                if direction == "pr":
                    kwargs["stdout"].write('{"comments": [], "pull_request": {"source_branch": "s", "target_branch": "t"}, "linked_work_items": []}')
                    return subprocess.CompletedProcess(command, 0, stderr="")
                return subprocess.CompletedProcess(command, 1, stderr="ERROR: transient")
            if name == "emit-handoff.py":
                result = old_run(command, capture_output=True, text=True)
                if result.stdout:
                    emitted.append(json.loads(result.stdout))
                return result
        gen_module.subprocess.run = fake_run
        try:
            if gen_module.main(["--organization", "org", "--project", "project", "--repository-id", "repo", "--work-item-id", "7", "--pull-request-id", "9", "--mode", "work-item-plus-pr-comments"]) != 0:
                fail("combined generator did not preserve successful work-item source")
        finally:
            gen_module.subprocess.run = old_run
        if not emitted or emitted[-1]["work_item"]["title"] != "ok" or emitted[-1]["normalization"]["status"] != "partial":
            fail("partial work-item handoff did not preserve source data and status")
        if "pr_comments" not in emitted[-1]["normalization"]["missing_fields"] or not emitted[-1]["normalization"]["warnings"]:
            fail("partial work-item handoff omitted missing-source metadata")
        passed("mocked generator preserves work-item when PR source fails")
        direction = "pr"
        gen_module.subprocess.run = fake_run
        try:
            if gen_module.main(["--organization", "org", "--project", "project", "--repository-id", "repo", "--work-item-id", "7", "--pull-request-id", "9", "--mode", "work-item-plus-pr-comments"]) != 0:
                fail("combined generator did not preserve successful PR source")
        finally:
            gen_module.subprocess.run = old_run
        if not emitted or emitted[-1]["pull_request"]["source_branch"] != "s" or emitted[-1]["normalization"]["status"] != "partial":
            fail("partial PR handoff did not preserve source data and status")
        if "work_item" not in emitted[-1]["normalization"]["missing_fields"] or not emitted[-1]["normalization"]["warnings"]:
            fail("partial PR handoff omitted missing-source metadata")
        with patch.dict(os.environ, dict(stale, ADO_WORK_ITEM_ID="77")), patch.object(gen_module.subprocess, "run", side_effect=fake_run):
            if gen_module.main(["--pull-request-url", explicit_url]) != 0:
                fail("generator failed on PR URL with stale environment")
        source = emitted[-1]["source"]
        if emitted[-1]["mode"] != "pr-comments" or source["work_item_id"] is not None:
            fail("environment added an unrelated work item to an explicit PR")
        if [source[k] for k in ("organization", "project", "repository_id", "pull_request_id")] != [
                "org", "My Project", "repo one", 123]:
            fail("generator mixed environment defaults with explicit PR identity")
        passed("explicit URL wins in combined generator")
        direction = "both"
        gen_module.subprocess.run = fake_run
        try:
            try:
                gen_module.main(["--organization", "org", "--project", "project", "--repository-id", "repo", "--work-item-id", "7", "--pull-request-id", "9", "--mode", "work-item-plus-pr-comments"])
            except SystemExit:
                pass
            else:
                fail("combined generator fabricated success when both sources failed")
        finally:
            gen_module.subprocess.run = old_run
        passed("mocked generator rejects combined all-source failure")
        direction = "auth"
        gen_module.subprocess.run = fake_run
        try:
            if gen_module.main(["--organization", "org", "--project", "project", "--repository-id", "repo", "--work-item-id", "7", "--pull-request-id", "9", "--mode", "work-item-plus-pr-comments"]) == 0:
                fail("authentication blocker was incorrectly treated as recoverable")
        finally:
            gen_module.subprocess.run = old_run
        passed("mocked generator keeps authentication blockers fatal")


        remote_cases = [
            ("https://dev.azure.com/contoso/My%20Project/_git/my-repo", ("contoso", "My Project", "my-repo", "https", False)),
            ("https://user@dev.azure.com/contoso/proj/_git/repo", ("contoso", "proj", "repo", "https", False)),
            ("https://dev.azure.com/contoso/_git/repo", ("contoso", "repo", "repo", "https-org-shorthand", True)),
            ("git@ssh.dev.azure.com:v3/contoso/proj/repo", ("contoso", "proj", "repo", "ssh", False)),
            ("ssh://git@ssh.dev.azure.com/v3/contoso/proj/repo", ("contoso", "proj", "repo", "ssh", False)),
            ("https://contoso.visualstudio.com/DefaultCollection/proj/_git/repo", ("contoso", "proj", "repo", "legacy-https", False)),
            ("https://contoso.visualstudio.com/proj/_git/repo", ("contoso", "proj", "repo", "legacy-https", False)),
            ("https://contoso.visualstudio.com/_git/repo", ("contoso", "repo", "repo", "legacy-https-org-shorthand", True)),
            ("contoso@vs-ssh.visualstudio.com:v3/contoso/proj/repo", ("contoso", "proj", "repo", "legacy-ssh", False)),
        ]
        for remote, expected in remote_cases:
            parsed_result = run_script("parse-git-remote.py", stdin_text=remote)
            expect_ok(parsed_result, "remote parser rejected a supported Azure DevOps remote")
            parsed_remote = json.loads(parsed_result.stdout)
            actual = (
                parsed_remote["organization"],
                parsed_remote["project"],
                parsed_remote["repository_id"],
                parsed_remote["remote_url_kind"],
                parsed_remote["inferred_project"],
            )
            if actual != expected:
                fail(f"remote parser mismatch: {actual}")
        for invalid_remote in (
            "https://github.com/o/r",
            "git@github.com:o/r.git",
            "file:///tmp/repo",
            "https://dev.azure.com/contoso",
            "",
        ):
            rejected_remote = run_script("parse-git-remote.py", stdin_text=invalid_remote)
            expect_fail_with(rejected_remote, "INVALID_REMOTE_URL", "unsupported remote was not rejected")
        secret_remote = run_script(
            "parse-git-remote.py",
            stdin_text="https://user:CREDENTIAL_SENTINEL_FOR_TEST@github.com/o/r",
        )
        expect_fail_with(secret_remote, "INVALID_REMOTE_URL", "non-ADO remote was not rejected")
        if "CREDENTIAL_SENTINEL_FOR_TEST" in secret_remote.stdout or "CREDENTIAL_SENTINEL_FOR_TEST" in secret_remote.stderr:
            fail("remote parser disclosed credential-bearing URL input")
        ado_credential_remote = run_script(
            "parse-git-remote.py",
            stdin_text="https://user:CREDENTIAL_SENTINEL_FOR_TEST@dev.azure.com/contoso/proj/_git/repo",
        )
        expect_ok(ado_credential_remote, "credential-bearing Azure DevOps remote was rejected")
        if "CREDENTIAL_SENTINEL_FOR_TEST" in ado_credential_remote.stdout or "CREDENTIAL_SENTINEL_FOR_TEST" in ado_credential_remote.stderr:
            fail("remote parser echoed an embedded credential")
        passed("Azure DevOps remote forms parse without credential disclosure")

        find_spec = importlib.util.spec_from_file_location("find_pull_request_regression", SCRIPTS_DIR / "find-pull-request.py")
        find_module = importlib.util.module_from_spec(find_spec)
        assert find_spec.loader is not None
        find_spec.loader.exec_module(find_module)
        old_search = find_module.lib.http_get_json
        requested_urls = []
        find_module.lib.http_get_json = lambda url, **kwargs: (
            requested_urls.append(url)
            or {"value": [
                {"pullRequestId": 9, "title": "late", "status": "active", "forkSource": {"repository": {"id": "fork-id", "name": "shop-fork"}}, "sourceRefName": "refs/heads/feature/x", "targetRefName": "refs/heads/main"},
                {"pullRequestId": 4, "title": "FAKE_TEST_PAT_SENTINEL", "status": "active", "sourceRefName": "refs/heads/feature/x", "targetRefName": "refs/heads/main"},
            ]}
        )
        captured = io.StringIO()
        old_pat = os.environ.get("AZURE_DEVOPS_PAT")
        os.environ["AZURE_DEVOPS_PAT"] = "FAKE_TEST_PAT_SENTINEL"
        old_argv = sys.argv
        try:
            sys.argv = ["find-pull-request.py"]
            with contextlib.redirect_stdout(captured):
                find_module.main(["--organization", "org", "--project", "My Project", "--repository-id", "repo", "--source-branch", "feature/x"])
        finally:
            sys.argv = old_argv
            find_module.lib.http_get_json = old_search
            if old_pat is None:
                os.environ.pop("AZURE_DEVOPS_PAT", None)
            else:
                os.environ["AZURE_DEVOPS_PAT"] = old_pat
        search_result = json.loads(captured.getvalue())
        if [candidate["pull_request_id"] for candidate in search_result["candidates"]] != [4, 9]:
            fail("pull request candidates were not sorted by id")
        if [candidate["fork_source"] for candidate in search_result["candidates"]] != [None, {"repository_id": "fork-id", "repository_name": "shop-fork"}]:
            fail("pull request candidates must tell a fork from the same repository")
        if search_result["candidates"][0]["title"] != "[REDACTED]":
            fail("pull request search did not redact the current PAT from a title")
        if "refs%2Fheads%2Ffeature%2Fx" not in requested_urls[0] or "My%20Project" not in requested_urls[0]:
            fail("pull request search URL did not encode branch or project")
        passed("mocked branch-to-pull-request lookup encodes and sorts candidates")
        old_search = find_module.lib.http_get_json
        find_module.lib.http_get_json = lambda url, **kwargs: requested_urls.append(url) or {"value": []}
        empty_output = io.StringIO()
        try:
            with contextlib.redirect_stdout(empty_output):
                find_module.main(["--organization", "org", "--project", "My Project", "--repository-id", "repo", "--source-branch", "refs/heads/feature/x", "--status", "completed", "--top", "500"])
        finally:
            find_module.lib.http_get_json = old_search
        empty_result = json.loads(empty_output.getvalue())
        if empty_result["candidate_count"] != 0 or empty_result["candidates"] != []:
            fail("empty pull request search did not return an empty envelope")
        if "searchCriteria.status=completed" not in requested_urls[-1] or "$top=100" not in requested_urls[-1]:
            fail("status filter or top clamp was not applied")
        if requested_urls[0] != requested_urls[-1].replace("searchCriteria.status=completed", "searchCriteria.status=active").replace("$top=100", "$top=20"):
            fail("refs/heads branch prefix changed the search reference")
        passed("empty lookup, branch normalization, status filter, and top clamp")
        for branch in ("HEAD", "", "feature/\nnew"):
            invalid_branch = run_script(
                "find-pull-request.py",
                "--organization", "org",
                "--project", "project",
                "--repository-id", "repo",
                "--source-branch", branch,
            )
            expect_fail_with(invalid_branch, "code: MISSING_INPUT", "invalid branch was not rejected")
        for flag, value in (("--organization", ".."), ("--organization", "a#b"), ("--project", "a/b"), ("--project", "a%2Fb"), ("--repository-id", "a?b")):
            invalid_segment = run_script(
                "find-pull-request.py",
                "--organization", "org",
                "--project", "project",
                "--repository-id", "repo",
                "--source-branch", "feature/x",
                flag,
                value,
            )
            expect_fail_with(invalid_segment, "code: MISSING_INPUT", "unsafe URL path segment was not rejected")

        fetch_spec = importlib.util.spec_from_file_location("fetch_pr_comments_additions", SCRIPTS_DIR / "fetch-pr-comments.py")
        fetch_module = importlib.util.module_from_spec(fetch_spec)
        assert fetch_spec.loader is not None
        fetch_spec.loader.exec_module(fetch_module)
        remote = run_script(
            "parse-git-remote.py",
            stdin_text="https://dev.azure.com/contoso/My%20Project/_git/r%C3%A9po%20one",
        )
        expect_ok(remote, "remote parser rejected encoded project/repository names")
        identifiers = json.loads(remote.stdout)
        fetch_args = [
            "--organization", identifiers["organization"],
            "--project", identifiers["project"],
            "--repository-id", identifiers["repository_id"],
            "--pull-request-id", "5",
        ]
        api_base = "https://dev.azure.com/contoso/My%20Project/_apis/git/repositories/r%C3%A9po%20one/pullRequests/5"
        responses_by_url = {
            api_base + "/threads?api-version=7.1": {"value": [{
                "id": 11, "status": "active", "comments": [{
                    "id": 12, "commentType": "text",
                    "author": {"id": "reviewer-id"},
                    "content": "Handle empty input",
                }],
            }]},
            api_base + "?api-version=7.1": {
                "pullRequestId": 5,
                "sourceRefName": "refs/heads/feature/x",
                "targetRefName": "refs/heads/main",
                "forkSource": {"name": "refs/heads/feature/x", "repository": {"id": "fork-id", "name": "shop-fork", "size": 1}},
            },
            api_base + "/workitems?api-version=7.1": {"value": [{"id": 7}, {"id": 8}, {"id": 9}]},
            "https://dev.azure.com/contoso/My%20Project/_apis/wit/workitems?ids=7%2C8%2C9&fields=System.Title,System.WorkItemType,System.State&errorPolicy=omit&api-version=7.1": {
                "value": [{"id": 7, "fields": {"System.Title": "Linked item"}}, None],
            },
        }
        class _CommentResponse:
            def __init__(self, payload):
                self.payload = payload
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return json.dumps(self.payload).encode("utf-8")
        class _CommentOpener:
            def open(self, request, timeout):
                if request.method != "GET" or request.full_url not in responses_by_url:
                    fail(f"comment fetch requested an incorrect endpoint: {request.method} {request.full_url}")
                return _CommentResponse(responses_by_url[request.full_url])
        old_opener = fetch_module.lib._HTTP_OPENER
        old_require = fetch_module.lib.require_pat
        fetch_module.lib._HTTP_OPENER = _CommentOpener()
        fetch_module.lib.require_pat = lambda: "encoding-regression-pat"
        try:
            for args in (
                fetch_args,
                ["--pull-request-url", "https://dev.azure.com/contoso/My%20Project/_git/r%C3%A9po%20one/pullrequest/5"],
            ):
                captured = io.StringIO()
                with contextlib.redirect_stdout(captured):
                    if fetch_module.main(args) != 0:
                        fail("comment fetch failed for encoded project/repository names")
                fetched = json.loads(captured.getvalue())
                if fetched["comments"][0]["content"] != "Handle empty input":
                    fail("remote-to-comment fetch lost reviewer feedback")
                if fetched["linked_work_items"][0]["title"] != "Linked item":
                    fail("remote-to-comment fetch lost linked work-item details")
                if len(fetched["linked_work_items"]) != 1 or fetched["unavailable_work_items"] != [8, 9]:
                    fail("a null or omitted linked item must be reported as unavailable")
                comments_file = tmp_dir / "encoded-pr-comments.json"
                comments_file.write_text(captured.getvalue(), encoding="utf-8")
                handoff = run_script(
                    "emit-handoff.py",
                    "--mode", "pr-comments",
                    "--organization", fetched["organization"],
                    "--project", fetched["project"],
                    "--repository-id", fetched["repository_id"],
                    "--pull-request-id", "5",
                    "--work-item-id", "null",
                    "--pr-comments-file", str(comments_file),
                )
                expect_ok(handoff, "fetched project/repository names failed handoff validation")
                state = json.loads(handoff.stdout)["normalization"]
                if state["status"] != "partial" or state["missing_fields"] != ["linked_work_items"] or "8, 9" not in state["warnings"][0]:
                    fail("the handoff must name unavailable linked items")
                comments_file.write_text(json.dumps({**fetched, "unavailable_work_items": []}), encoding="utf-8")
                complete = run_script("emit-handoff.py", "--mode", "pr-comments", "--organization", "contoso", "--project", "p",
                                      "--repository-id", "r", "--pull-request-id", "5", "--work-item-id", "null",
                                      "--pr-comments-file", str(comments_file))
                expect_ok(complete, "complete comment handoff failed")
                if json.loads(complete.stdout)["normalization"]["status"] != "pass":
                    fail("remote-to-comment handoff was unexpectedly partial")
                if json.loads(handoff.stdout)["pull_request"]["fork_source"] != {"repository_id": "fork-id", "repository_name": "shop-fork"}:
                    fail("the handoff must name the source repository of a fork")
        finally:
            fetch_module.lib._HTTP_OPENER = old_opener
            fetch_module.lib.require_pat = old_require
        passed("decoded remote identifiers and encoded PR URLs produce complete comment handoffs")
        flattened = fetch_module._flatten(
            [{"id": 11, "status": "active", "comments": [{
                "id": 12,
                "commentType": "system",
                "author": {"id": "reviewer-id", "displayName": "Reviewer", "uniqueName": "reviewer@example.com"},
            }]}],
            "org",
            "project",
            "repo",
            5,
            {"pullRequestId": 5, "createdBy": {"id": "author-id", "displayName": "Author", "uniqueName": "author@example.com"}, "isDraft": True},
            [],
            False,
        )
        comment = flattened["comments"][0]
        if comment["comment_type"] != "system" or comment["author_id"] != "reviewer-id":
            fail("flattened PR comment omitted type or stable commenter identity")
        if flattened["pull_request"]["created_by"]["id"] != "author-id" or flattened["pull_request"]["is_draft"] is not True \
                or flattened["pull_request"]["fork_source"] is not None:
            fail("flattened PR metadata omitted creator identity or draft state")
        passed("flattened PR comments expose type and stable author identities")


if __name__ == "__main__":
    main()
