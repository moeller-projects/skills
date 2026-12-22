# Task Planning — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger Check

- [ ] Task is NOT writing requirements or acceptance criteria — use spec-writing first.

For small single-engineer work, check the numbered list, inline estimates, done conditions, unknowns and critical path. Use the full graph checks only for the full format.

## Task Quality Check

- [ ] Every task is independently shippable — no horizontal layers (data layer, API layer, UI layer).
- [ ] Every task has a concrete `done_when` condition that is verifiable, not subjective.
- [ ] Tasks that cannot be made atomic are replaced with spikes that have a timebox and a decision-output done condition.

## Estimate Check

- [ ] Understood tasks have estimates. Spikes have timeboxes. Blocked estimates can be blank or pending.
- [ ] `estimate_reliability: low` is set for any task with unresolved unknowns or unvalidated assumptions.
- [ ] No estimate is fabricated for a task that depends on an unresolved unknown.

## Unknowns Check

- [ ] All unknowns are in the `unknowns:` section with a unique ID (U-01, U-02, ...).
- [ ] Each unknown names what must be resolved and who can resolve it.
- [ ] No unknown is hidden inside a task title or description.
- [ ] With no unknowns, say so explicitly using the chosen plan format.

## Dependencies Check

- [ ] Hard blockers are distinguished from soft ordering preferences.
- [ ] Each dependency states why it is a dependency, not just that it exists.

## Critical Path Check

- [ ] Critical path is listed as an ordered chain of task IDs.
- [ ] Tasks not on the critical path are identifiable as parallelizable.
- [ ] If all tasks are independent, the plan states that explicitly.

## Validation Check

- [ ] Validation steps cover the full delivery, not just individual tasks.
- [ ] Validation steps are executable. Planned checks are clearly distinguished from observed results.
- [ ] Work-item tasks retain `work-item-alignment` source mapping and acknowledged scope deltas in the same report.
- [ ] Internal coverage/evidence review is automatic; primitive reports are not duplicated as mandatory exact blocks.

## Error Format

```text
error: <what went wrong during planning>
unknown: <what must be resolved before planning can continue>
recovery: <action taken — e.g., replaced tasks with spikes, stopped plan at unknown>
```
