---
name: test-strategy
description: "Use when planning test coverage: select levels, edge cases and flake remedies. For writing or implementing tests use test-driven-development."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Test Strategy
  version: "3.1.0"
  summary: Plan resilient test coverage by selecting levels, cases, and flake-risk remedies; route test writing and behavior implementation to test-driven-development.
---

# Test Strategy

## Purpose

Plan and improve test strategy, coverage, edge-case validation, test levels, and E2E stability without implementing the behavior under test.

## Workflow

1. Map each requirement to an observable outcome. Choose the lowest-cost test level that proves it. Mock or assert internals only when they are part of the contract.
2. Include happy paths, failures, boundaries with a history of defects and race conditions where relevant. Keep cases independent. Explain the risk each test covers.
3. Specify deterministic conditions for E2E checks. When an environment is unavailable, state the gap and re-enable condition. Investigate instability before retries.
4. Distinguish release blockers from optional improvements. State `none` for no gaps. Planned cases supply no execution evidence.

## Output Contract

Default:

```text
test-plan:
1. ...

coverage-gaps:
- ...
cases:
- case: <acceptance-criterion case>
  given: <precondition>
  when: <action>
  then: <observable outcome>
  level: unit|integration|e2e
  priority: critical|high|medium|low

risk:
- ...
```

## Handoffs

- Use `work-item-alignment` when cases derive from a work item; preserve criterion IDs, authoritative behavior, and unverified gaps in this report.
- Hand off test writing and behavior implementation to `test-driven-development`.
- Accepts work from `codebase-onboarding` once the test surface to cover is identified.
- Accepts work from `codebase-audit` when code changes require new or updated test coverage.
- Accepts work from `spec-writing` when acceptance criteria need test-case translation; `spec-writing` owns criteria authoring.

## Error Handling

Resolve ambiguous behavior before assigning expected results. If a proposed check exposes a failure, revisit the assumptions and preserve existing regression coverage.

## Assets

- `assets/templates/output.md` — read for the full plan or single-case template.
- `assets/examples/happy-path.md` — read when a concrete happy-path test-plan example is needed.
- `assets/examples/edge-case.md` — read when documenting an unavailable E2E environment scenario.

## Rules

- `rules/behavior-over-implementation.md` — read when choosing mocks or assertion boundaries.
- `rules/e2e-stability.md` — read when designing browser or end-to-end checks.
- `rules/edge-cases.md` — read when testing limits, races or invalid inputs.
- `rules/flaky-test-reduction.md` — read when investigating unreliable tests or retries.
- `rules/meaningful-coverage.md` — read when prioritizing coverage gaps.

## Tests

- `tests/validation-checklist.md` — use when reviewing a test plan for release gaps.
