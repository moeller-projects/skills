---
name: discovery
description: Use when the problem is vague, assumptions need pressure-testing, or options must be compared before commitment. Do not use when scope is fixed and the output must be an executable task breakdown with dependencies and done criteria.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Discovery
  version: "2.0.0"
  summary: Investigate unclear problems, pressure-test assumptions, and compare tradeoffs; compose clarify-change for human decisions.
  invocation: "model"
---
# Discovery

## Purpose

Investigate unclear problems, challenge assumptions, surface blind spots, and compare options. Discovery owns investigation and tradeoffs; `clarify-change` owns the human-decision conversation.


## Workflow

1. Restate the problem, constraints, and success bar from the request and available evidence. Investigate facts before escalating a decision; use `clarify-change` for remaining material choices and bring its answers back into the analysis.
2. MUST audit assumptions, risks, unknowns, and hidden dependencies.
3. MUST generate a small set of materially different options.
4. MUST compare tradeoffs, pressure-test MVP scope, and note blind spots.
5. Recommend a path with explicit next steps and unresolved blockers. Return to the authorized caller once needed decisions are settled; do not ask for a second confirmation or treat an exploration request as implementation authority.

## Output Contract

Default:

```text
problem:
- ...

assumptions:
- ...

options:
1. ...

recommendation:
- ...

next:
- ...
```

## Handoffs

- Use `clarify-change` with the investigation, tradeoffs, and resume point whenever a material human decision remains. Fold its decisions into this report rather than emitting another full contract.
- Use `workflow-authorization` for experiments, artifact edits, and downstream execution; reuse existing grants and request only missing permissions.
- Hand off to `spec-writing` when exploration resolves the problem into a concrete requirement or policy-writing task.
- Hand off to `task-planning` when scope is fixed and the next output must be an executable task plan with dependencies and done criteria.
- Consult `domain-modeling` for vocabulary and hard-to-reverse decision analysis; `clarify-change` still owns material human choices, and records are edited only within the caller's authority.

## Error Handling

1. Local: If evidence is unavailable, state the gap and its effect on the recommendation; use `clarify-change` only when resolving it actually requires a human decision.
2. Flow: Skip option comparison if only one viable path exists; state the reasoning explicitly.
3. Recovery: Return to the problem restatement step if new information invalidates prior assumptions.

## Validation Checklist

- [ ] Problem restated with constraints and success bar.
- [ ] Assumptions audited before options are generated.
- [ ] At least 2 materially different options (unless only 1 is viable; ruled-out list required).
- [ ] Recommendation includes blind spots.
- [ ] Material human decisions use `clarify-change`; blockers are explicit, and settled scope is not reconfirmed.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read when formatting a discovery result.
- `assets/examples/happy-path.md` — read when an example with multiple viable options is needed.
- `assets/examples/edge-case.md` — read when documenting a single viable option and its ruled-out alternatives.
- `scripts/validate-output.py` — use as ordinary static lint of a candidate output; it does not run experiments or behavioral evaluations.
- `tests/run-validation.py` — run when validating the skill implementation; only execute when test execution is explicitly authorized.
- `tests/validation-checklist.md` — read when reviewing the skill's validation requirements.

## References

- See `references/workflow.md` when applying the investigation workflow and returning decisions to the caller.
- See `references/examples.md` when a compact decision-artifact example is needed.

## Rules

- `rules/assumption-audit.md` — read before generating options to separate facts, assumptions, and unknowns.
- `rules/option-generation.md` — read when multiple strategy paths need comparison.
- `rules/decision-readiness.md` — read when preparing the recommendation and next steps.
