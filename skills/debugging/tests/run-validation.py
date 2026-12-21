#!/usr/bin/env python3
"""Static contract checks for the debugging skill; run only when authorized."""

import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SKILL_DIR = Path(__file__).resolve().parents[1]


def load_validator():
    spec = importlib.util.spec_from_file_location("debugging_validator", SKILL_DIR / "scripts" / "validate-output.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_text


def main() -> None:
    if "--help" in sys.argv:
        print("Usage: run-validation.py")
        print("Run static contract checks for the debugging skill.")
        return
    required = [
        SKILL_DIR / "SKILL.md", SKILL_DIR / "metadata.json",
        SKILL_DIR / "scripts" / "validate-output.py",
        SKILL_DIR / "tests" / "validation-checklist.md",
        SKILL_DIR / "assets" / "templates" / "output.md",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("missing required files: " + ", ".join(missing))
    validate = load_validator()
    valid = """status: fixed
root_cause:
- finding: stale field name
- evidence: minimal repro and bisect
repro_steps:
- run the failing test
fix:
- update field name
verification:
- original repro passes
regression_check:
- fixture test passes
open_risks:
- none
"""
    if validate(valid):
        raise SystemExit("valid output rejected")
    invalid = valid.replace("status: fixed", "status: guessing").replace("- evidence: minimal repro and bisect", "- evidence:")
    errors = validate(invalid)
    if not any("status must be" in error for error in errors):
        raise SystemExit("invalid status not rejected")
    if not any("evidence" in error for error in errors):
        raise SystemExit("empty evidence not rejected")
    hypothesis = valid.replace("status: fixed", "status: hypothesized").replace(
        "- run the failing test", "- not run: execution is unavailable; inspect supplied trace and source"
    )
    if validate(hypothesis):
        raise SystemExit("static hypothesis with explicit unavailable loop rejected")
    for verification in (
        "- original repro still fails",
        "- full suite passes",
        "- original repro passes\n- original reproduction still fails",
        "- original repro passed; original failure did not pass",
    ):
        report = valid.replace("- original repro passes", verification)
        if not any("fixed requires observed" in error for error in validate(report)):
            raise SystemExit(f"fixed accepted without a consistent original pass: {verification}")
    if validate(valid.replace("original repro passes", "the original test command passes")):
        raise SystemExit("documented original test command result rejected")
    partial_verification = valid.replace(
        "- original repro passes",
        "- original repro passes at the reviewed revision\n- full suite not run: not authorized",
    )
    if validate(partial_verification):
        raise SystemExit("verified original repro rejected because an additional check was unrun")
    for verification in (
        "- original repro passes at abc123; full suite not run: not authorized",
        "- original reproduction passed at abc123, full suite not run: not authorized",
        "- full suite not run: not authorized; original failure now passes at abc123",
    ):
        mixed_verification = valid.replace("- original repro passes", verification)
        if validate(mixed_verification):
            raise SystemExit("passing original repro rejected because the same item includes an unrun supplementary check")
    for verification in (
        "- original repro not run: not authorized\n- full suite passes",
        "- full suite passes; original reproduction was not authorized",
        "- original repro passes at abc123; original repro not run at the reviewed revision",
    ):
        unrun_original = valid.replace("- original repro passes", verification)
        if not any("fixed requires observed" in error for error in validate(unrun_original)):
            raise SystemExit("supplementary passing check hid an explicitly unrun original repro")
    unrun_fix = valid.replace("- original repro passes", "- not run: test execution was not authorized")
    if not any("fixed requires observed" in error for error in validate(unrun_fix)):
        raise SystemExit("fixed status with explicitly unrun verification accepted")
    confirmed_unrun_fix = unrun_fix.replace("status: fixed", "status: confirmed")
    if validate(confirmed_unrun_fix):
        raise SystemExit("confirmed cause with unrun post-fix verification rejected")
    supplied = valid.replace(
        "- evidence: minimal repro and bisect",
        "- evidence: user-supplied pre-fix failure and causal bisect at abc123; original repro passes at def456",
    )
    if validate(supplied):
        raise SystemExit("attributable supplied causal evidence rejected")
    missing_finding = valid.replace("- finding: stale field name\n", "")
    errors = validate(missing_finding)
    if not any("finding" in error for error in errors):
        raise SystemExit("missing root-cause finding not rejected")
    print("Debugging validation completed successfully.")


if __name__ == "__main__":
    main()
