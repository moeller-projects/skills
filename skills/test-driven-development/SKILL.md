---
name: test-driven-development
description: "Use when implementing behavior, fixing bugs or writing regression tests with a failing test first. For a coverage plan use test-strategy."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Test-Driven Development
  version: "3.0.0"
  summary: Drive behavior implementation with a failing test first, then minimal passing code and refactoring; use for feature, bugfix, and behavior-change tests.
---

# Test-Driven Development

## Purpose

Prove every behavior change with a test that was watched failing and then passing. A test never seen failing may test nothing; implementation written before its test has no executable specification.

## Workflow

1. Use the existing observable/public boundary by default. Choose the test boundary from the code and `codebase-design`. Explain the choice and clarify any unresolved behavior or contract before writing the test.
2. Restate the required behavior as a testable assertion and pick the smallest next slice. For test-only requests, add coverage without changing the implementation; retain a genuine pre-fix failure when available and state when it cannot be observed safely.
3. RED. Write the test first and run it. Confirm failure on the intended assertion. Correct setup errors before proceeding.
4. GREEN. For implementation requests, apply `rules/smallest-complete-change.md` and rerun the test. For test-only requests, leave the implementation alone.
5. REFACTOR. Keep cleanup small and rerun affected tests after each change.
6. Keep tests with the change. Repeat per slice; review coverage and evidence internally and carry any gaps into the caller's final report.

## Output Contract

Report the following evidence per behavior slice. When composed by a caller, fold it into that caller's report rather than adding a second mandatory block:

```text
status: verified|unverified|red|blocked
cycle:
- behavior: <the behavior slice under test>
  red: <attributable test command/revision and intended failing output, or "unverified: <reason>">
  green: <minimal change if requested, command/revision and passing output, or "unverified: <reason>">
  refactor: <cleanup made, or "none">
open_risks:
- <untested edge or follow-up slice, or "none">
```

`status: verified` requires genuine failing-before-passing evidence from authorized checks at identified revisions. Attributable user-supplied runs may supply evidence; do not require a rerun merely because the user ran it. `status: red` requires an observed intended failure with the requested work unfinished. Use `unverified` when required runs are missing, unavailable, or unrelated to the latest change, including test-only coverage whose pre-fix failure cannot be observed. Use `blocked` for a prerequisite that prevents the requested edits. `green` denotes only an observed passing run; neither user approval nor written tests substitute for RED/GREEN evidence.

## Handoffs

- Use `work-item-alignment` for work-item scope, acceptance mappings, and evidence gaps; include its contribution in the caller's existing report.
- Hand off failures with unknown root cause to `debugging`; return here with the confirmed cause.
- Hand off suite-level strategy, coverage planning, and flaky-test reduction to `test-strategy`.
- Hand off seam-placement and module-shape questions to `codebase-design`.
- Test-quality doctrine, including behavior-over-implementation guidance, belongs to `test-strategy`; consult it when choosing assertions and seams.

- Hand off commit boundaries and history planning for the finished slices to `git-planning`.

## Error Handling

1. If the new test passes immediately, the behavior already exists or the test is wrong; investigate before writing any implementation.
2. If the test command is unavailable or excluded, report `status: unverified`, state the exact verification gap, and continue implementation when the requested code change is otherwise actionable. Do not claim an observed RED or GREEN run.
3. If a failure cannot be reproduced as a failing test, hand off to `debugging` rather than guessing at a fix.
4. If the minimal pass tempts a hard-coded or fake implementation, note it in `open_risks` and add the next behavior slice that forces the general case.

## Validation Checklist

- [ ] The test was written before new implementation; test-only requests did not silently expand into fixes.
- [ ] The failing run was observed on the intended assertion, or the exact unauthorized/unavailable verification gap was recorded.
- [ ] The implementation is the minimal change that turns the test green; if it was not run, status remains unverified.
- [ ] No functionality was added beyond what a test demands.
- [ ] In-loop refactoring stayed green or the verification gap was recorded. Substantial redesign was deferred to review.
- [ ] The test ships together with the change.
- [ ] Exceptions (prototype, docs-only) were stated explicitly, not silently skipped.

## Rules

- `rules/smallest-complete-change.md` — read before writing a GREEN implementation or any fix.
