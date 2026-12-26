---
name: codebase-audit
description: "Use when auditing a subsystem for defects, security gaps or performance bottlenecks. For a diff use pr-review."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Codebase Audit
  version: "4.2.0"
  summary: Audit subsystem correctness, security, maintainability, and measured performance; return evidence-backed findings without applying fixes.
---

# Codebase Audit

## Purpose

Audit a whole codebase or subsystem for correctness, maintainability, security, and modernization safety. Produce findings and a patch plan; an audit request does not authorize applying fixes.

## Workflow

1. Map entry points, build and deployment configuration, dependencies and tests. Trace inputs through storage and output. Prioritize untrusted input, authorization, money, writes, shared state and jobs. State expected load and unread areas.
2. Verify each finding against actual callers and constraints. Rank critical, high, medium and low defects ahead of cleanup.
3. Recommend the smallest safe change. Order patches by dependency and identify the checks each critical path needs. Keep unsupported claims in the risk section.

## Output Contract

Return the complete audit in this format.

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

Use `- none` for an empty section. A clean audit needs no invented patch steps. Separate observed results, unrun checks and residual risk. Classify demonstrable failures at expected load as correctness defects. Require measurements for speed tuning.

## Severity

Rate the effect in this codebase at the expected load, not the type of defect. Name the caller or input that reaches it.

| Severity | Meaning | Example |
|---|---|---|
| critical | An attacker or normal use can cause a breach, lost or corrupted data, or an outage for most users | SQL built from a request parameter |
| high | Wrong results or a crash on a path that users reach, without a workaround | a crash for every user without a profile |
| medium | A defect that needs unusual conditions, or has a workaround | a missing timeout on a rarely slow call |
| low | No wrong behavior today, but it makes a future defect likely | duplicated validation rules |

If you can't show that the defect can be reached, lower it by one level and state the open question under `risk`.

## Handoffs

- Accepts work from `codebase-onboarding` once the code surface to review or refactor is identified.
- Accepts work from `discovery` when analysis resolves into a concrete code quality or security concern.
- Hand off to `test-strategy` when fixes require new or updated test coverage.
- Hand off to `task-planning` when the patch plan needs an executable task breakdown with dependencies and done criteria.
- Consult `codebase-design` for module-shape findings (depth, seams, interfaces) — use its vocabulary in the finding.

## Error Handling

If a patch would be unsafe, identify the missing safeguard. Revise recommendations when new evidence changes the risk. Leave implementation and rollback to the caller.

## Assets

- `assets/templates/output.md` — read when formatting the review output.
- `assets/examples/happy-path.md` — read for a mixed bug/cleanup review example.
- `assets/examples/edge-case.md` — read when performance is requested without profiling data.

## Rules

- `rules/complexity-reduction.md` — read when comparing simplifications or abstractions.
- `rules/correctness-first.md` — read when ranking defects alongside cleanup.
- `rules/legacy-safety.md` — read when changing fragile or under-tested behavior.
- `rules/minimal-mutation.md` — read when deciding whether a rewrite is necessary.
- `rules/performance-when-real.md` — read when classifying a bottleneck or a scale defect.
- `rules/injection-safety.md` — read when assessing injection risks.
- `rules/secrets-in-source.md` — read when checking for exposed secrets.
- `rules/authz-checks.md` — read when checking authorization boundaries.

## Tests

- `tests/validation-checklist.md` — use when auditing a patch plan or a clean verdict.
