---
name: debugging
description: "Use when diagnosing local crashes, stack traces, failing tests or regressions with an unknown root cause. For production outages use incident-response."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Debugging
  version: "3.1.0"
  summary: Find and verify root causes of local development failures through deterministic reproduction and evidence.
---

# Debugging

## Purpose

Find the confirmed root cause of a local development failure, fix it, and preserve a regression check without confusing symptoms for causes.

## Workflow

1. Capture the exact symptom, command, inputs, environment, recent changes, and expected behavior. Treat a user-reported failure and supplied evidence as ground truth; do not require rerunning it.
2. Build the smallest reproducible local loop. Reuse attributable supplied observations. When evidence is incomplete, state the missing experiment and its predicted outcome.
3. Start with the innermost exception. Find the throwing frame at the top in .NET and Node, or at the bottom in Python. Trace its callers and rank hypotheses from evidence.
4. Isolate one variable at a time and bisect when the search space supports it. Tag temporary debug logs uniquely and remove them before completion.
5. Confirm a root cause only with a falsifiable experiment, whether observed directly or supplied with attributable command/revision/results; correlation, static plausibility, and unrelated passing checks are insufficient.
6. When a fix is requested and supported by evidence, apply the narrowest maintainable change at the root cause. Before editing, search every caller of the changed function and fix shared code once. Verify the original repro and nearby behavior on the updated code; a diagnosis-only request is not a fix grant.
7. Preserve a regression test with genuine failing-before-passing evidence when available. Write the requested check even when execution is unavailable, but report unobserved results and any missing seam accurately.
8. Stop and escalate when required state, ownership, or safe evidence is unavailable, preserving artifacts and the next owner/action.


## Output Contract

Use these diagnosis fields; when composed by another workflow, contribute the evidence and status to its report instead of requiring a second exact block:

```text
status: reproduced|hypothesized|confirmed|fixed
root_cause:
- finding: <cause or best current hypothesis>
- evidence: <observations or experiments supporting it>
repro_steps:
- <ordered deterministic command/input/environment step>
fix:
- <change made, or "not applied" if diagnosis is not fixed>
verification:
- <for fixed, "original repro passes at <revision>" with observed evidence, otherwise report results or why checks were not run>
regression_check:
- <authorized check result, or "not run: explain the missing check or seam">
open_risks:
- <remaining uncertainty, impact, or "none">
```

`status` MUST be one of the four listed values. `root_cause` MUST contain non-empty `finding` and `evidence` list items; every other listed section MUST contain at least one meaningful item. Use `hypothesized` when no causal experiment is evidenced. Supplied evidence is not weaker merely because the user produced it, but a trace alone does not establish causality. `confirmed` requires causal evidence; `fixed` additionally requires the original failure to pass at the changed revision. Missing or unrun checks remain gaps and cannot be approved into passing.

## Handoffs

- Hand off live production incidents to `incident-response`.
- Hand off code-quality or security review without a concrete failure to `codebase-audit`.
- Hand off test-suite design after the root cause is confirmed and a coverage gap remains to `test-strategy`.
- Hand off pull-request review requests to `pr-review`.

## Error Handling

For intermittent failures, record timing, environment, state and multiple observations. If reproduction fails, retain the attempt and identify the missing prerequisite. When causes remain tied, run the smallest distinguishing experiment in scope. Escalate unsafe or inaccessible cases with the last known state.

## Assets

- `assets/templates/output.md` — use when a separate diagnosis report needs a template.
- `assets/examples/happy-path.md` — consult for a confirmed local regression with a minimal reproduction.

## References

- `references/workflow.md` — consult when the diagnosis needs detailed flow, evidence standards, or escalation guidance.
- `references/examples.md` — consult when status transitions or representative cases are needed.

## Rules

- `rules/evidence-and-bisection.md` — read when isolating competing causes or a regression range.
- `rules/reproduce-first.md` — read when reproduction is incomplete or intermittent.
- `rules/confirmation-and-regression.md` — read when distinguishing a confirmed cause from a verified fix.

## Tests

- `tests/validation-checklist.md` — use when auditing causal evidence or a disputed fix.
