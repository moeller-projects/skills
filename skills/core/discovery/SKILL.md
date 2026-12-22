---
name: discovery
description: "Use when brainstorming an idea, exploring an unclear problem or comparing options and tradeoffs. For settled requirements use spec-writing."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Discovery
  version: "3.1.0"
  summary: Investigate unclear problems, pressure-test assumptions, and compare tradeoffs.
  invocation: "model"
---
# Discovery

## Purpose

Identify the real goal, the assumptions that matter and the most promising direction.

## Workflow

1. Restate the problem, constraints and success criteria. Separate facts from assumptions and open questions.
2. Identify hidden dependencies and risks that could change the decision.
3. Compare at least two viable options when tradeoffs exist. Give the benefit, cost and smallest useful scope of each.
4. Recommend a path. Explain why it fits now, what evidence would change it and what remains blocked.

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

- Hand off to `spec-writing` when exploration resolves the problem into a concrete requirement or policy-writing task.
- Hand off to `task-planning` when scope is fixed and the next output must be an executable task plan with dependencies and done criteria.
- Consult `domain-modeling` for vocabulary and hard-to-reverse decision analysis; the user still owns material human choices, and records are edited only within the caller's authority.

## Error Handling

If one option is viable, list rejected alternatives with reasons. When evidence changes an assumption, revisit only affected options and state the remaining uncertainty.

## Assets

- `assets/templates/output.md` — read when formatting a discovery result.
- `assets/examples/happy-path.md` — read when an example with multiple viable options is needed.
- `assets/examples/edge-case.md` — read when documenting a single viable option and its ruled-out alternatives.

## References

- See `references/workflow.md` when resuming a blocked investigation or deciding how much exploration is needed.

## Rules

- `rules/assumption-audit.md` — read when uncertain facts could change the choice.
- `rules/decision-readiness.md` — read when handoff depends on an unresolved decision.
- `rules/option-generation.md` — read when comparing competing approaches.

## Tests

- `tests/validation-checklist.md` — use when reviewing a recommendation for readiness.
