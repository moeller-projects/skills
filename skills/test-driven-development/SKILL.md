---
name: test-driven-development
description: Drive implementation with a failing test first, or write regression tests for behavior whose implementation is already handled. Use when implementing a feature, bugfix, refactoring, or behavior change, or for a test-only regression request; distinguish test-only coverage work from implementing the fix. Before writing implementation code, write the test first. Do not use for diagnosing a failure with unknown root cause (use debugging), designing an overall test suite or coverage plan (use test-strategy), or documentation-only and configuration-only changes with no behavior.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Test-Driven Development
  version: "2.0.0"
  summary: Drive behavior implementation with a failing test first, then minimal passing code and refactoring; use for feature, bugfix, and behavior-change tests.
---

# Test-Driven Development

## Purpose

Prove every behavior change with a test that was watched failing and then passing. A test never seen failing may test nothing; implementation written before its test has no executable specification.


## Workflow

1. Use the existing observable/public boundary by default. Name the seam and rationale before writing the test; resolve technical seam choices from code and `codebase-design`, using `clarify-change` only for material user-owned behavior or contract decisions.
2. Restate the required behavior as a testable assertion and pick the smallest next slice. For test-only requests, add coverage without changing the implementation; retain a genuine pre-fix failure when available and state when it cannot be observed safely.
3. RED: write the test first. Use `workflow-authorization` for the actual test command and any implicit build/restore. Observe failure on the intended assertion when authorized; otherwise record RED as unobserved, not as evidence.
4. GREEN: for implementation requests, write the minimal change following `rules/smallest-complete-change.md`; run authorized checks and read their output. Test-only work does not authorize a fix. Without a passing observation, implementation remains unverified.
5. REFACTOR: keep cleanup small and rerun within the matching grants assessed by `workflow-authorization`. Unrun refactoring is unverified, never green.
6. Keep tests with the change. Repeat per slice; review coverage and evidence internally and carry any gaps into the caller's final report.


## Output Contract

Report the following evidence per behavior slice. When composed by a caller, fold it into that caller's report rather than adding a second mandatory block:

```text
status: verified|unverified|red|blocked
cycle:
- behavior: <the behavior slice under test>
  red: <attributable test command/revision and intended failing output, or "unverified: run not authorized or unavailable">
  green: <minimal change if requested, command/revision and passing output, or "unverified: run not authorized or unavailable">
  refactor: <cleanup made, or "none">
open_risks:
- <untested edge or follow-up slice, or "none">
```

`status: verified` requires genuine failing-before-passing evidence from authorized checks at identified revisions. Attributable user-supplied runs may supply evidence; do not require a rerun merely because the user ran it. `status: red` requires an observed intended failure with the requested work unfinished. Use `unverified` when required runs are missing, unavailable, or unrelated to the latest change, including test-only coverage whose pre-fix failure cannot be observed. Use `blocked` for a prerequisite that prevents the requested edits. `green` denotes only an observed passing run; neither user approval nor written tests substitute for RED/GREEN evidence.

## Handoffs

- Use `workflow-authorization` for scope and execution permission; reuse matching grants without weakening test/build/restore boundaries.
- Use `clarify-change` for material behavior or contract decisions, then resume the authorized slice.
- Use `work-item-alignment` for work-item scope, acceptance mappings, and evidence gaps; include its contribution in the caller's existing report.
- Hand off failures with unknown root cause to `debugging`; return here with the confirmed cause.
- Hand off suite-level strategy, coverage planning, and flaky-test reduction to `test-strategy`.
- Hand off seam-placement and module-shape questions to `codebase-design`.
- Test-quality doctrine, including behavior-over-implementation guidance, belongs to `test-strategy`; consult it when choosing assertions and seams.
- Hand off final done-or-passing claims to `verification-before-completion`, which owns the completion evidence gate.
- Hand off commit boundaries and history planning for the finished slices to `git-planning`.

## Error Handling

1. If the new test passes immediately, the behavior already exists or the test is wrong; investigate before writing any implementation.
2. If explicit authorization is absent, or the test command is unavailable, report `status: unverified`, state the exact verification gap, and continue implementation when the requested code change is otherwise actionable. Do not claim an observed RED or GREEN run.
3. If a failure cannot be reproduced as a failing test, hand off to `debugging` rather than guessing at a fix.
4. If the minimal pass tempts a hard-coded or fake implementation, note it in `open_risks` and add the next behavior slice that forces the general case.

## Validation Checklist

- [ ] Seams were named before the first test; technical choices used evidence and material human decisions used `clarify-change`.
- [ ] The test was written before new implementation; test-only requests did not silently expand into fixes.
- [ ] The failing run was observed on the intended assertion, or the exact unauthorized/unavailable verification gap was recorded.
- [ ] The implementation is the minimal change that turns the test green; if it was not run, status remains unverified.
- [ ] No functionality was added beyond what a test demands.
- [ ] In-loop refactoring stayed green when authorized; otherwise its verification gap was recorded. Substantial redesign was deferred to review.
- [ ] The test ships together with the change.
- [ ] Exceptions (prototype, docs-only) were stated explicitly, not silently skipped.

## Rules

- `rules/smallest-complete-change.md` — read before writing a GREEN implementation or any fix.
