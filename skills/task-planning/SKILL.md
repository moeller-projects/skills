---
name: task-planning
description: "Use when breaking settled scope into tasks with dependencies, estimates and done conditions. For implementation use plan-execution."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Task Planning
  version: "4.1.1"
  summary: Break work into atomic, shippable tasks with explicit dependencies, critical path, estimates, and definitions of done.
---

# Task Planning

## Purpose

Decompose settled scope into independently shippable outcomes. Use `discovery` for unresolved direction, `spec-writing` for missing requirements and `plan-execution` for implementation.

## Workflow

1. Map scope and success criteria to tasks. Identify decisions and unknowns with owners. Hold only dependent work.
2. Give each slice a stable ID and observable done condition. Explain hard dependencies separately from preferences. Identify the critical path and parallel work.
3. Record estimate reliability. Leave blocked estimates pending. Use a timeboxed spike when uncertainty prevents a sound split.
4. Check coverage of requirements, integration boundaries and the whole delivery. On scope changes, revise only affected tasks and explain estimate changes.

## Output Contract

For a small single-engineer job, number tasks with inline estimates and done conditions, then state unknowns and critical path. Use the full graph for shared, multi-sprint or cross-team plans.

```text
tasks:
- id: T-01
  title: ...
  estimate: S|M|L|pending
  estimate_reliability: high|low
  depends_on: []
  done_when: ...

dependencies:
- T-01 → T-02: reason

risks:
- ...

critical_path:
- T-01 → T-03 → T-05

unknowns:
- U-01: ...

validation:
- ...
```

## Handoffs

- Use `work-item-alignment` when decomposing work-item requirements; carry source IDs, acknowledged deltas, and planned checks into the existing task artifact/report.
- Consume `spec-writing` output when scope, requirements, and acceptance criteria are stable enough to decompose into executable tasks.
- Hand off execution of the confirmed task graph to `plan-execution`.
- After producing the task graph, hand off to implementation or review skills only when a downstream request targets code, tests, docs, or operations work.

## Assets

- `assets/templates/output.md` — read for a full graph or spike template.
- `assets/examples/happy-path.md` — read when planning a clear feature delivery.
- `assets/examples/edge-case.md` — read when unknowns block planning.

## References

- Read `references/workflow.md` when planning a spike or choosing between short and full formats.

## Rules

- `rules/vertical-slicing.md` — read when a task spans layers or cannot ship independently.
- `rules/unknown-exposure.md` — read when classifying dependencies on unknowns.
- `rules/estimate-integrity.md` — read when sizing work with limited evidence.
- `rules/critical-path.md` — read for competing dependency chains.

## Tests

- `tests/validation-checklist.md` — use when reviewing a graph for delivery readiness.
