#!/usr/bin/env python3
"""run-validation.py

Purpose: Validate PR Review validator presence, severity ordering, and verdict consistency behavior.
Inputs: Repository working tree containing the PR Review skill directory.
Outputs: PASS lines to stdout; validator diagnostics to stderr with exit code 1 on the first failure.
Side effects: None.

Requires Python 3.9+, standard library only. Run with: python tests/run-validation.py
"""

import re
import subprocess
import sys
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


if __name__ == "__main__":
    main()
