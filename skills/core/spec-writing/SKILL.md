---
name: spec-writing
description: "Use when writing a spec, requirements, acceptance criteria or an OpenSpec proposal from notes or tickets. For implementation tasks use task-planning."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Spec Writing
  version: "4.2.0"
  summary: Turn requests or azure-devops handoffs into structured, version-aware specs with risk tiers, acceptance criteria, policy gates, and optional OpenSpec proposal output.
---

# Spec Writing

## Purpose

Author or revise testable requirements from briefs, research or work-item handoffs. Preserve the baseline on revision. Use the official workflow for OpenSpec lifecycle operations.

## Workflow

1. Read the goal, constraints and settled scope. For work items, preserve source authority and traceability through `work-item-alignment`.
2. Define explicit IN and OUT scope. Give each testable requirement an ID and link GIVEN/WHEN/THEN criteria to it.
3. Review risks, policy and security gates. Record changes and version impact. Keep unresolved requirements blocked, with open question IDs, owners and due dates.
4. Apply only requested edits. Preserve other changes. Report blockers and distinguish planned checks from observed results.

## Output Contract

Keep requested spec/OpenSpec artifacts at their canonical paths rather than repeating the written spec in completion chat. Default:

```text
spec:
- goal:
- scope:
- requirements:
- acceptance_criteria:

risk_tier: # Low | Medium | High | Critical

quality_gates:
- ...

open_questions:
- ...
```

For `output_format=openspec` include the proposal fields in `assets/templates/output.md`. Resolve paths from the active schema. Omit delta files when `skip_specs` applies.

## Handoffs

- Use `work-item-alignment` for work-item baselines, requirement/criterion mapping, scope-owner acknowledgment, and source freshness. Include its evidence in the spec/report, not a second mandatory output block.
- Accept normalized `azure-devops` handoff JSON when Azure DevOps context must be converted into a spec or OpenSpec proposal.
- Hand off to `task-planning` when the spec is stable and the next output must be an executable task breakdown with dependencies and done criteria.
- Hand off OpenSpec lifecycle work (continue, apply, verify, sync, archive) to the official `openspec-*` skills from `Fission-AI/OpenSpec`; this skill only authors the spec and serializes it into proposal shape.

## Error Handling

Preserve conflicting requirements until the user resolves them. Naming an owner or date cannot resolve a blocker. If no governance rules apply, report that explicitly.

## Assets

- `assets/templates/output.md` — read for the OpenSpec fields or a full spec template.
- `assets/examples/happy-path.md` — read when drafting a password-reset spec.
- `assets/examples/edge-case.md` — read when resolving conflicting requirements.

## References

- Read `references/workflow.md` when restructuring a draft or resolving readiness gaps.
- Read `references/artifact-schema.md` when checking the output schema.
- Read `references/openspec-format.md` when serializing an OpenSpec proposal.

## Rules

- `rules/diff-versioning.md` — read when revising a baseline or versioned spec.
- `rules/policy-gates.md` — read when approval, security or regulatory requirements apply.
- `rules/requirement-quality.md` — read when a requirement is hard to test.
- `rules/acceptance-criteria.md` — read when criteria are ambiguous or difficult to observe.
- `rules/handoff-consumption.md` — read when consuming normalized handoff data.
- `rules/openspec-format.md` — read when emitting an OpenSpec proposal.

## Tests

- `tests/validation-checklist.md` — use when reviewing a spec for implementation readiness.
