# Task Planning — Output Template

## Default (tasks + dependencies + risks + critical path + unknowns + validation)

```text
tasks:
- id: T-01
  title: <what the task delivers — end-to-end shippable slice>
  estimate: S|M|L|pending
  estimate_reliability: high|low
  depends_on: []
  done_when: <concrete, verifiable completion condition>

- id: T-02
  title: ...
  estimate: M
  estimate_reliability: high
  depends_on: [T-01]
  done_when: ...

dependencies:
- T-01 → T-02: <why T-02 needs T-01 to complete first>

risks:
- <risk description> — <likelihood: low|medium|high> / <impact: low|medium|high|critical>

critical_path:
- T-01 → T-02 → T-05
- blocked_future: <planned task IDs only; describe unplanned blocked work outside the path>

unknowns:
- U-01: <what must be resolved> — owner: <person or team>

validation:
- <how to confirm the full delivery is complete and correct>
```

## Spike Template (task with unresolved uncertainty)

A spike is a regular task entry within the full output. Place it under `tasks:` alongside any follow-on work it unblocks:

```text
tasks:
- id: T-01
  title: Spike — <what needs to be understood>
  timebox: <hours or days>
  estimate_reliability: low
  depends_on: []
  done_when: Decision recorded in ADR or equivalent; T-02 unblocked.

- id: T-02
  title: <follow-on task enabled by spike outcome>
  estimate: M
  estimate_reliability: low
  depends_on: [T-01]
  done_when: <concrete, verifiable condition>

dependencies:
- T-01 → T-02: T-02 cannot be scoped until the spike decision is recorded.

risks:
- Spike may conclude the approach is not viable — impact: high / likelihood: low

critical_path:
- T-01 → T-02

unknowns:
- U-01: <what must be resolved> — owner: <person or team>

validation:
- Spike outcome is documented; T-02 estimate updated to high reliability before work begins.
```

## Fast Path (small, single-engineer delivery)

For one engineer and no cross-team dependency, use a numbered list with estimates and done conditions. Add one line each for unknowns and critical path. Use the full graph when someone else needs to act on it.

1. T-01 (S) Reject missing customer IDs. Done when the API returns 400 for an empty ID.
2. T-02 (S, after T-01) Show the validation message. Done when the form identifies the missing ID.

Unknowns — none.
Critical path — T-01 → T-02.

## Rules

- Every task must be independently shippable — no horizontal layers.
- `done_when` must be concrete and verifiable, not subjective ("works correctly" is not a done condition).
- Mark uncertainty with `estimate_reliability: low`. Leave the estimate pending when an unresolved dependency prevents sizing.
- For full graphs, unknowns live in the `unknowns:` section, not inside task titles.
- Critical path must list task IDs in order, not just name the area of risk.
- Work-item plans include `work-item-alignment` evidence in the caller's existing artifact/report, not another required output block.
