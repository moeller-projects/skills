#!/usr/bin/env python3
"""run-validation.py

Purpose: Validate Incident Response validator presence, status/severity enforcement, timeline timestamps, and follow-up ownership.
Inputs: Repository working tree containing the Incident Response skill directory.
Outputs: PASS lines to stdout; FAIL to stderr with exit code 1 on the first failure.
Side effects: None.

Requires Python 3.9+, standard library only. Run with: python tests/run-validation.py
"""

import os
import subprocess
import sys
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]


def passed(message: str) -> None:
    print(f"PASS: {message}")


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def run_validator(validator: Path, input_text: str, *, env=None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(validator)],
        input=input_text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
        shell=False,
        env=env,
    )


VALID = """status: resolved
severity: SEV2

impact:
- checkout 500s for 18% of requests, 14:07Z-14:31Z

timeline:
- 14:07Z alerts — elevated 5xx
- 14:16Z on-call — rolled back deploy 1f42c

mitigation:
1. rolled back deploy 1f42c within the incident lead's production grant; prior artifact preserved
- recovery: verified — checkout 5xx at 0.1% baseline for 9 minutes

root-cause:
- trigger: deploy 1f42c required a missing config key
- root cause: pipeline does not validate config keys

follow-ups:
- add config validation — owner: platform team

comms:
- status page updated
"""


def main() -> None:
    validator = SKILL_DIR / "scripts" / "validate-output.py"
    if not validator.is_file():
        fail("missing validate-output.py")
    passed("validator exists")

    result = run_validator(validator, VALID)
    if result.returncode != 0 or result.stdout.strip() != "OK":
        fail(f"valid incident unexpectedly failed validation: {result.stdout}{result.stderr}")
    passed("valid incident passes validation")

    legacy_encoding = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    result = run_validator(validator, VALID, env=legacy_encoding)
    if result.returncode != 0 or result.stdout.strip() != "OK":
        fail(f"UTF-8 incident rejected with non-UTF-8 process encoding: {result.stdout}{result.stderr}")
    unverified = VALID.replace("- recovery: verified", "- recovery: unverified")
    result = run_validator(validator, unverified, env=legacy_encoding)
    if result.returncode == 0 or "resolved requires recovery" not in result.stderr:
        fail("non-UTF-8 process encoding bypassed recovery evidence validation")
    passed("UTF-8 input is independent of process encoding and preserves recovery gates")

    bad_status = VALID.replace("status: resolved", "status: fixed")
    result = run_validator(validator, bad_status)
    if result.returncode == 0 or "invalid status" not in result.stderr:
        fail("invalid status not reported")
    passed("invalid status is rejected")

    bad_timeline = VALID.replace("- 14:07Z alerts — elevated 5xx", "- just now alerts — elevated 5xx")
    result = run_validator(validator, bad_timeline)
    if result.returncode == 0 or "missing UTC timestamp" not in result.stderr:
        fail("timeline timestamp failure not reported")
    passed("timeline timestamps are enforced")

    orphan_followup = VALID.replace("add config validation — owner: platform team", "add config validation")
    result = run_validator(validator, orphan_followup)
    if result.returncode == 0 or "missing owner" not in result.stderr:
        fail("ownerless follow-up not reported")
    second_bad_timeline = VALID.replace(
        "- 14:16Z on-call — rolled back deploy 1f42c",
        "- 14:16Z on-call — rolled back deploy 1f42c\n- no timestamp — observed recovery",
    )
    result = run_validator(validator, second_bad_timeline)
    if result.returncode == 0 or "observed recovery" not in result.stderr:
        fail("invalid later timeline entry not reported")
    passed("all timeline entries are checked")

    second_ownerless_followup = VALID.replace(
        "- add config validation — owner: platform team",
        "- add config validation — owner: platform team\n- audit alerts",
    )
    result = run_validator(validator, second_ownerless_followup)
    if result.returncode == 0 or "audit alerts" not in result.stderr:
        fail("invalid later follow-up entry not reported")
    passed("all follow-up entries are checked")

    empty_sections = VALID.replace("- checkout 500s for 18% of requests, 14:07Z-14:31Z", "").replace(
        "1. rolled back deploy 1f42c within the incident lead's production grant; prior artifact preserved\n- recovery: verified — checkout 5xx at 0.1% baseline for 9 minutes", ""
    ).replace("- status page updated", "")
    result = run_validator(validator, empty_sections)
    if result.returncode == 0 or "empty 'impact:' section" not in result.stderr or "empty 'mitigation:' section" not in result.stderr or "empty 'comms:' section" not in result.stderr:
        fail("empty required incident sections not reported")
    passed("required incident sections cannot be empty")
    unknown_resolved = VALID.replace("root cause: pipeline does not validate config keys", "root cause: unknown")
    result = run_validator(validator, unknown_resolved)
    if result.returncode == 0 or "cannot be marked resolved" not in result.stderr:
        fail("unknown root cause was allowed to resolve")
    passed("unknown root cause requires monitoring")

    missing_evidence = VALID.replace(
        "verified — checkout 5xx at 0.1% baseline for 9 minutes",
        "verified —\n- incident lead notified",
    )
    result = run_validator(validator, missing_evidence)
    if result.returncode == 0 or "resolved requires recovery" not in result.stderr:
        fail("unrelated mitigation bullet accepted as recovery evidence")
    passed("verified recovery requires same-line evidence")

    for recovery in (
        "unresolved — error rate remains above threshold; incident lead approved closure",
        "unverified — checks not run; incident lead approved closure",
        "verified — checks not run; incident lead approved closure",
    ):
        invalid_recovery = VALID.replace(
            "verified — checkout 5xx at 0.1% baseline for 9 minutes", recovery,
        )
        result = run_validator(validator, invalid_recovery)
        if result.returncode == 0 or "resolved requires recovery" not in result.stderr:
            fail("approval allowed unresolved or unrun recovery to be marked resolved")
    passed("resolution requires recovery evidence, not approval")

    print("\nIncident Response validation completed successfully.")


if __name__ == "__main__":
    main()
