---
name: spec-writing
description: Use when turning ambiguous requests, tickets, research, or normalized azure-devops handoffs into an implementation-ready spec or OpenSpec proposal. Do not use when the task is pure code implementation or governance review with no new spec-authoring step.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Spec Writing
  version: "3.0.0"
  summary: Turn requests or azure-devops handoffs into structured, version-aware specs with risk tiers, acceptance criteria, policy gates, and optional OpenSpec proposal output.
---

# Spec Writing

## Purpose

Extract requirements, create structured specs, validate requirement quality while authoring, manage spec diffs while evolving a spec, enforce versioning, and produce implementation-ready artifacts.

## Use When

- Creating a freeform implementation-ready spec from user input, tickets, or research.
- Consuming a normalized azure-devops handoff JSON to generate a spec from Azure DevOps work item data.
- Emitting an OpenSpec proposal from a spec produced by this skill or a prior session.
- Producing implementation-ready artifacts from ambiguous requests.

## Avoid When

- The user only wants code.
- The task has no requirement or spec component.
- The task is validating, scoring, or diffing an existing spec file with no new authoring step.
- The task is pure OpenSpec governance with no spec-authoring step.

## Workflow

1. Read the supplied goals, constraints, and settled scope; establish work-item authority through `work-item-alignment` when applicable. Choose freeform or OpenSpec output without reconfirming known decisions.
2. Use `clarify-change` for material behavior, terminology, audience, or scope decisions not settled by evidence. Keep unresolved requirements visibly blocked rather than inventing answers.
3. Write testable requirements and GIVEN/WHEN/THEN acceptance criteria; review ambiguity, policy gaps, risk tier, and source traceability automatically.
4. Deliver or apply the requested spec edits through `workflow-authorization`, preserving unrelated content and the baseline/change trail. Report remaining blockers and planned checks, not fictional execution results.

## Output Contract

Complete spec/handoff payload; use `concise-output` for human delivery. Keep requested spec/OpenSpec artifacts at their canonical paths rather than repeating the written spec in completion chat. Default:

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

When `output_format=openspec`:

```text
output_format: openspec
openspec_proposal:
  path: proposals/
  change_path: openspec/changes/<change-name>/
  metadata_file: .openspec.yaml
  proposal_file: proposal.md
  skip_specs: true # omit delta_spec_files when no capability delta is needed
  delta_spec_files:
  - specs/<capability>/spec.md
  required_apply_files:
  - tasks.md
  optional_files:
  - design.md
```

## Handoffs

- Use `workflow-authorization` for scoped edits and any execution permissions; requested targeted revisions do not need an extra overwrite confirmation.
- Use `clarify-change` for remaining material human decisions, then resume authoring without a final reconfirmation round.
- Use `work-item-alignment` for work-item baselines, requirement/criterion mapping, scope-owner acknowledgment, and source freshness. Include its evidence in the spec/report, not a second mandatory output block.
- Accept normalized `azure-devops` handoff JSON when Azure DevOps context must be converted into a spec or OpenSpec proposal.
- Hand off to `task-planning` when the spec is stable and the next output must be an executable task breakdown with dependencies and done criteria.
- Hand off OpenSpec lifecycle work (continue, apply, verify, sync, archive) to the official `openspec-*` skills from `Fission-AI/OpenSpec`; this skill only authors the spec and serializes it into proposal shape.

## Error Handling

1. Local: If requirements conflict, preserve both positions and route the actual decision through `clarify-change`; an owner/date alone does not make the spec implementation-ready.
2. Flow: Skip policy gate checks when no governance rules are defined; note the omission explicitly.
3. Recovery: Preserve the prior spec version as a baseline when diffing or versioning changes.
4. Existing files: Apply authorized targeted revisions in place and preserve user changes. Use `workflow-authorization` for an unrequested wholesale replacement or newly expanded scope; a matching filename alone is not a new approval gate.

## Validation Checklist

- [ ] Every requirement is testable (no "should", "might", "as needed").
- [ ] Every AC follows GIVEN/WHEN/THEN format (see `rules/acceptance-criteria.md`).
- [ ] Conflicting requirements surfaced as open questions, not resolved by assumption.
- [ ] IN and OUT scope are both explicit.
- [ ] Every open question has an owner and due date; unresolved in-scope decisions block readiness unless explicitly excluded by the user.
- [ ] Work-item requirements remain authoritative and traceable; requested targeted edits preserve unrelated content.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read when producing the standard output contract.
- `assets/examples/happy-path.md` — read when drafting a password-reset spec.
- `assets/examples/edge-case.md` — read when resolving conflicting requirements.
- `scripts/validate-output.py` — run when validating output structure.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to validate skill output.
- `tests/validation-checklist.md` — read when reviewing validation requirements.

## References

- Read `references/workflow.md` for the detailed workflow after selecting the output mode.
- Read `references/artifact-schema.md` when checking the output schema.
- Read `references/openspec-format.md` when serializing an OpenSpec proposal.
- Read `references/examples.md` when comparing sample specs.

## Rules

- `rules/requirement-quality.md` — read when checking requirement testability.
- `rules/acceptance-criteria.md` — read when writing GIVEN/WHEN/THEN criteria.
- `rules/diff-versioning.md` — read when evolving an existing authored spec.
- `rules/policy-gates.md` — read when governance or policy constraints apply.
- `rules/handoff-consumption.md` — read when consuming normalized handoff data.
- `rules/openspec-format.md` — read when emitting an OpenSpec proposal.
