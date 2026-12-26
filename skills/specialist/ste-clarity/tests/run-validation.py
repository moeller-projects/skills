#!/usr/bin/env python3
"""Run the linter's self-test and check the fixture that breaks the rules on purpose."""

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
LINTER = SKILL_DIR / "scripts" / "ste_lint.py"
FIXTURE = SKILL_DIR / "examples" / "linter-fixture.md"
EXPECTED = {
    "semicolon", "phrasal-verb", "formal-synonym", "marketing-adjective", "nominalization", "complex-preposition",
    "long-sentence", "synonym-rotation", "dangling-conjunction", "passive-voice", "present-perfect",
}


def run(*args):
    return subprocess.run([sys.executable, "-B", str(LINTER), *args],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)


def main():
    result = run("--selftest")
    if result.returncode or "selftest OK" not in result.stdout:
        sys.exit(f"FAIL: self-test\n{result.stdout}{result.stderr}")
    result = run("--json", str(FIXTURE))
    if result.returncode != 1:
        sys.exit(f"FAIL: the fixture must exit 1, got {result.returncode}\n{result.stderr}")
    findings = json.loads(result.stdout)["violations"]
    rules = {finding["rule"] for finding in findings}
    if rules != EXPECTED:
        sys.exit(f"FAIL: missing rules {sorted(EXPECTED - rules)}, unexpected rules {sorted(rules - EXPECTED)}")
    code_start = FIXTURE.read_text(encoding="utf-8").splitlines().index("## Fenced code (no findings expected)") + 1
    if any(finding["line"] > code_start for finding in findings):
        sys.exit("FAIL: the linter reported fenced code")
    print("PASS: ste-clarity self-test and fixture")


if __name__ == "__main__":
    main()
