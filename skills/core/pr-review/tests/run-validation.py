#!/usr/bin/env python3
"""run-validation.py

Purpose: Validate PR Review validator presence, severity ordering, verdict consistency, and the dangling-refs scan.
Inputs: Repository working tree containing the PR Review skill directory.
Outputs: PASS lines to stdout; validator diagnostics to stderr with exit code 1 on the first failure.
Side effects: Creates and removes a small Git repository in the system temp folder.

Requires Python 3.9+, standard library only. Run with: python tests/run-validation.py
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]


def passed(message: str) -> None:
    print(f"PASS: {message}")


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def run_validator(validator: Path, input_text: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(validator)],
        input=input_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
        shell=False,
    )


def check_dangling_refs() -> None:
    script = SKILL_DIR / "scripts" / "dangling-refs.py"
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)

        def git(*args: str) -> None:
            subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)

        def write(path: str, text: str) -> None:
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_bytes(text.encode("utf-8"))

        def scan(folder: str, *args: str) -> tuple[int, dict]:
            done = subprocess.run([sys.executable, str(script), *args], cwd=repo / folder, env=env,
                                  capture_output=True, text=True, encoding="utf-8", check=False)
            return done.returncode, json.loads(done.stdout) if done.stdout else {}

        git("init", "-q")
        write("src/users.py", "def load_user():\n    pass\n\ndef load_user_list():\n    pass\n\ndef moved_one():\n    pass\n")
        write("src/Größe.py", "def size_of():\n    pass\n")
        write("src/old name.js", "function $format() {}\n// a comment that keeps this file similar enough\n// to be a rename\n")
        write("web/page.py", "from src.users import load_user\nload_user()\n# load_user_list was here\nsize_of()\nmoved_one()\n")
        write("web/view.js", "$format(1)\r\n")
        git("add", ".")
        git("commit", "-qm", "base")
        git("branch", "base")
        write("src/users.py", "def fetch_user():\n    pass\n")
        write("src/other.py", "def moved_one():\n    pass\n")
        (repo / "src/Größe.py").unlink()
        write("src/new name.js", "function $render2() {}\n// a comment that keeps this file similar enough\n// to be a rename\n")
        (repo / "src/old name.js").unlink()
        git("add", ".")
        git("commit", "-qm", "change")

        code, report = scan(".", "--base", "base")
        found = {item["name"]: item for item in report.get("dangling", [])}
        if code != 1 or sorted(found) != ["$format", "load_user", "load_user_list", "size_of"]:
            fail(f"dangling-refs: wrong names (exit {code}): {report}")
        if found["load_user"]["breaking"] != ["web/page.py:1: from src.users import load_user", "web/page.py:2: load_user()"]:
            fail(f"dangling-refs: wrong callers: {found['load_user']}")
        if found["load_user_list"]["breaking"] or found["load_user_list"]["mentions"] != ["web/page.py:3: # load_user_list was here"]:
            fail(f"dangling-refs: a comment is only a mention: {found['load_user_list']}")
        if found["size_of"]["defined_in"] != "src/Größe.py" or found["$format"]["breaking"] != ["web/view.js:1: $format(1)"]:
            fail(f"dangling-refs: wrong file or caller: {found}")
        if [(item["name"], item["removed_from"], item["defined_at"]) for item in report["still_defined"]] != \
                [("moved_one", "src/users.py", ["src/other.py:1"])] or report["not_searched"]:
            fail(f"dangling-refs: a name that is still defined must be reported: {report}")
        passed("dangling-refs finds callers of removed names, in files with any name")

        if scan("src", "--base", "base") != (code, report):
            fail("dangling-refs: a subfolder changes the result")
        passed("dangling-refs gives the same result from a subfolder")

        write("web/late.py", "fetch_user()\n")
        write("src/users.py", "")
        code, report = scan("web", "--base", "HEAD", "--worktree")
        if code != 1 or [item["breaking"] for item in report["dangling"]] != [["web/late.py:1: fetch_user()"]]:
            fail(f"dangling-refs: uncommitted edits and untracked files are missing: {report}")
        if scan(".", "--base", "HEAD")[0] != 0 or scan(".", "--base", "no-such-ref")[0] != 2:
            fail("dangling-refs: wrong exit code")
        passed("dangling-refs covers the working tree and reports errors")

        write("src/store.py", "class Store:\n    def update(self):\n        pass\n    def f(self):\n        pass\n")
        git("add", ".")
        git("commit", "-qm", "store")
        write("src/store.py", "class Store:\n    pass\n")
        code, report = scan(".", "--base", "HEAD", "--worktree")
        if code != 0 or report["not_searched"] != ["f", "update"] or report["dangling"]:
            fail(f"dangling-refs: names it did not search must be reported: {report}")
        git("reset", "-q", "--hard", "HEAD~1")
        passed("dangling-refs names what it could not check")

        git("checkout", "-q", "--", ".")
        git("clean", "-qfd")
        git("branch", "change")
        git("checkout", "-q", "base")
        write("web/newer.py", "size_of()\n")
        git("add", ".")
        git("commit", "-qm", "the target moved on")
        args = ("--base", "base", "--head", "change")
        code, report = scan(".", *args, "--after-merge")
        found = {item["name"]: item["breaking"] for item in report["dangling"]}
        if report["merge"] != "clean" or found["size_of"] != ["web/newer.py:1: size_of()", "web/page.py:4: size_of()"]:
            fail(f"dangling-refs: a caller that only the target has is missing: {report}")
        if "merge" in scan(".", *args)[1] or "newer.py" in json.dumps(scan(".", *args)[1]):
            fail("dangling-refs: without --after-merge only the change counts")
        write("src/users.py", "def load_user(name):\n    pass\n")
        git("commit", "-qam", "conflict")
        code, report = scan(".", *args, "--after-merge")
        if code != 1 or report["merge"] != "conflict" or report["conflicts"] != ["src/users.py"]:
            fail(f"dangling-refs: the merge conflict is missing: {report}")
        if scan(".", "--base", "base", "--worktree", "--after-merge")[0] != 2:
            fail("dangling-refs: --after-merge needs a commit")
        passed("dangling-refs searches the merge result and names conflicts")


def main() -> None:
    validator = SKILL_DIR / "scripts" / "validate-output.py"
    if not validator.is_file():
        fail("missing validate-output.py")
    passed("validator exists")

    valid = """verdict: request-changes
summary: adds discount logic; division by zero unguarded

findings:
- F1 [blocker] src/discount.ts:14 — division by zero
  why: NaN totals
  suggestion: guard itemCount
- F2 [nit] src/discount.ts:3 — abbreviated name
  why: consistency
  suggestion: rename to percentage

out-of-scope:
- legacy pricing uses floats

not-checked:
- none

risk:
- one-time price change on re-render
"""
    result = run_validator(validator, valid)
    if result.returncode != 0 or result.stdout.strip() != "OK":
        fail(f"valid review unexpectedly failed validation: {result.stdout}{result.stderr}")
    label_outside_findings = valid.replace(
        "summary: adds discount logic; division by zero unguarded",
        "summary: [BLOCKER] adds discount logic; division by zero unguarded",
    )
    result = run_validator(validator, label_outside_findings)
    if result.returncode != 0 or result.stdout.strip() != "OK":
        fail("severity labels outside findings were incorrectly rejected")
    passed("severity labels are scoped to findings")

    passed("valid review passes validation")
    for broken in (valid.replace("why: NaN totals", "why:"), valid.replace(":14", ":0"),
                   valid.replace("findings:", "findings:\n- none"), valid + "\nfindings:\n- none\n",
                   valid.replace("request-changes", "request-changes approve"),
                   valid.replace("suggestion: guard itemCount", "suggestion:"),
                   valid.replace("risk:\n- one-time price change on re-render", "risk:\n- <risk>")):
        if run_validator(validator, broken).returncode == 0:
            fail("malformed or ambiguous review accepted")
    passed("empty fields, contradictory findings and duplicate sections are rejected")

    unsorted = """verdict: request-changes
summary: findings out of order

findings:
- F1 [nit] src/a.ts:1 — trivial
  why: taste
  suggestion: rename
- F2 [blocker] src/b.ts:2 — defect
  why: data loss
  suggestion: guard

out-of-scope:
- none

not-checked:
- none

risk:
- none
"""
    result = run_validator(validator, unsorted)
    if result.returncode == 0 or "not sorted by severity" not in result.stderr:
        fail("severity ordering failure not reported")
    passed("severity ordering is enforced")

    bad_verdict = """verdict: approve
summary: approve with open blocker

findings:
- F1 [blocker] src/auth.ts:9 — session not revoked
  why: hijacked session survives
  suggestion: revoke sessions

out-of-scope:
- none

not-checked:
- none

risk:
- none
"""
    result = run_validator(validator, bad_verdict)
    if result.returncode == 0:
        fail("verdict/findings inconsistency not reported")
    passed("verdict consistency is enforced")
    empty_request_changes = """verdict: request-changes
summary: no findings

findings:

out-of-scope:
- none

not-checked:
- none

risk:
- none
"""
    result = run_validator(validator, empty_request_changes)
    if result.returncode == 0 or "no blocker or major finding exists" not in result.stderr:
        fail("request-changes without findings not reported")
    incomplete_finding = valid.replace("  why: NaN totals\n", "").replace("  suggestion: guard itemCount\n", "")
    result = run_validator(validator, incomplete_finding)
    if result.returncode == 0 or "each finding must include why" not in result.stderr or "each finding must include suggestion" not in result.stderr:
        fail("incomplete finding quality not reported")
    passed("finding quality fields are enforced")
    comment_blocker = valid.replace("verdict: request-changes", "verdict: comment")
    result = run_validator(validator, comment_blocker)
    if result.returncode == 0 or "require request-changes" not in result.stderr:
        fail("comment verdict concealed a blocker")
    passed("all verdicts reject concealed blocker findings")
    unknown_finding = valid.replace("- F1 [blocker]", "- F1 [critical]")
    result = run_validator(validator, unknown_finding)
    if result.returncode == 0 or "invalid severity label" not in result.stderr:
        fail("unknown finding severity was accepted")
    passed("unknown finding severities are rejected")
    missing_issue = valid.replace(" — division by zero", "")
    result = run_validator(validator, missing_issue)
    if result.returncode == 0 or "nonempty issue" not in result.stderr:
        fail("finding without an issue was accepted")
    passed("finding issue text is required")

    missing_id = valid.replace("- F2 [nit]", "- [nit]")
    result = run_validator(validator, missing_id)
    if result.returncode == 0 or "must start with ID F2" not in result.stderr:
        fail("finding without a sequential ID was accepted")
    passed("finding IDs are required and sequential")
    missing_not_checked = valid.replace("not-checked:\n- none\n\n", "")
    result = run_validator(validator, missing_not_checked)
    if result.returncode == 0 or "missing 'not-checked:' section" not in result.stderr:
        fail("review without a not-checked section was accepted")
    passed("not-checked section is required")
    for path in (SKILL_DIR / "assets" / "examples" / "happy-path.md", SKILL_DIR / "assets" / "examples" / "edge-case.md",
                 SKILL_DIR / "references" / "examples.md"):
        for block in re.findall(r"```text\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
            if block.startswith("verdict:"):
                result = run_validator(validator, block)
                if result.returncode != 0:
                    fail(f"shipped example {path.relative_to(SKILL_DIR)} breaks the output contract: {result.stderr}")
    passed("shipped examples satisfy the output contract")
    check_dangling_refs()


if __name__ == "__main__":
    main()
