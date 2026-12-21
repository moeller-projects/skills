---
name: codebase-audit
description: Use when reviewing a whole codebase or subsystem for systemic code quality, security, refactoring, or evidence-backed performance concerns. Inspect application and library code for correctness, maintainability, injection flaws, authorization gaps, secrets, unsafe input handling, complexity, legacy modernization, and measured bottlenecks. Do not use for pull request, diff, patch, changeset, or merge-request review or author-facing feedback; use `pr-review` instead. Do not use for test quality or coverage, documentation, or infrastructure or deployment review.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Codebase Audit
  version: "3.0.0"
  summary: Audit subsystem correctness, security, maintainability, and measured performance; return evidence-backed findings without applying fixes.
---

# Codebase Audit

## Purpose

Audit a whole codebase or subsystem for correctness, maintainability, security, and modernization safety. Produce findings and a patch plan; an audit request does not authorize applying fixes.

## Workflow
1. MUST map before judging: README, build and deploy config, dependencies, entry points, and tests; trace the main flows from input to storage to output and read fully the paths with untrusted input, money, auth, data writes, background jobs, and shared state. Name the expected load. On a large codebase, go deep where a mistake costs most and list unread areas under `risk`.
2. Establish current behavior, constraints, and failure risks from evidence; use `clarify-change` only for material intended-behavior or scope decisions that remain unresolved.
3. MUST find the highest-value correctness and maintainability issues first.
4. Recommend the smallest safe change and name critical-path verification needs. Use `workflow-authorization` before experiments or separately requested implementation; unrun checks remain evidence gaps.
5. MUST treat performance work as evidence-driven; skip it when no profiling data exists.
6. MUST present findings, patch order, and residual risk.

## Output Contract

Complete audit payload; use `concise-output` for human delivery. Default:

```text
findings:
- [severity] file:line — issue
  why: why it matters, grounded in observed behavior or evidence
  fix: exact actionable change

patch-plan:
1. ordered step naming the file/surface and action

risk:
- residual risk, or none
```

Each finding MUST include a precise location, issue, why, and fix. If no supported finding exists, write `- none` rather than inventing one. Order substantive patch steps when a correction is needed. A clean audit with no required action uses `patch-plan: - none`; keep performed checks and inspection limits in the evidence/risk record rather than inventing future work. Risk MUST state residual risk or explicit `none`. A performance concern without profiling, benchmark, or production measurements is an evidence gap and MUST NOT be presented as a severity-ranked defect. Scale defects judged against the expected load (check-then-write races, unbounded growth, a query per item, per-process state that must be shared) are correctness findings, not performance concerns.

## Handoffs

- Use `workflow-authorization` for scoped permission reuse and missing grants; internal evidence review does not need another approval.
- Use `clarify-change` for remaining material human decisions, then resume the audit without reconfirming settled scope.
- Accepts work from `codebase-onboarding` once the code surface to review or refactor is identified.
- Accepts work from `discovery` when analysis resolves into a concrete code quality or security concern.
- Hand off to `test-strategy` when fixes require new or updated test coverage.
- Hand off to `task-planning` when the patch plan needs an executable task breakdown with dependencies and done criteria.
- Consult `codebase-design` for module-shape findings (depth, seams, interfaces) — use its vocabulary in the finding.

## Error Handling

1. Local: If evidence for a finding is insufficient, note the gap and move to the next issue.
2. Flow: Skip performance changes when no profiling data exists; abort if the proposed patch surface is unsafe.
3. Recovery: Revise recommendations when new evidence contradicts them. Leave implementation and any rollback to the authorized caller; never silently edit code to make an audit pass.

## Validation Checklist

- [ ] Findings sorted by severity: critical → high → medium → low.
- [ ] Each finding has file, line, issue, and exact fix.
- [ ] Patch steps are in safe application order.
- [ ] Performance changes included only when profiling data exists.
- [ ] Residual risks and unrun checks listed; no implementation or passing claim is inferred from a patch plan.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read when formatting the review output.
- `assets/examples/happy-path.md` — read for a mixed bug/cleanup review example.
- `assets/examples/edge-case.md` — read when performance is requested without profiling data.
- `scripts/validate-output.py` — run when validating a generated review output.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to validate skill output.
- `tests/validation-checklist.md` — read when checking the skill's validation requirements.

## References

- `references/examples.md` — read for sample findings and patch plans.

## Rules

- `rules/correctness-first.md` — read when assessing correctness.
- `rules/minimal-mutation.md` — read when selecting the smallest safe patch.
- `rules/complexity-reduction.md` — read when evaluating complexity.
- `rules/performance-when-real.md` — read for evidence-based performance concerns.
- `rules/legacy-safety.md` — read when reviewing legacy modernization.
- `rules/injection-safety.md` — read when assessing injection risks.
- `rules/secrets-in-source.md` — read when checking for exposed secrets.
- `rules/authz-checks.md` — read when checking authorization boundaries.
