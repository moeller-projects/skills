# Plan review <id>: <work-item title>

```text
verdict: pass|partial|fail
round: <1-3>
reviewed_at: <ISO timestamp>
reviewer: independent|not independent
work_item: <id, revision and fetch time for this review>
baseline: unchanged|changed, <what changed and how the plan was reconciled>
openspec_validate: passed|failed|not run, <reason>|not applicable
artifacts:
- <spec or graph path> <output of git hash-object>
```

Leave the derived OpenSpec `tasks.md` out of `artifacts`, because the build ticks its boxes.

## Requirements and acceptance criteria

One row for each requirement and criterion in the work item.

| ID | The work item asks for | Spec clause | Task | Planned check | Result |
| --- | --- | --- | --- | --- | --- |
| <456-AC1> | <Support agents can't export> | <export/spec.md, "Access"> | <T-02> | <Export as support agent returns 403> | covered\|deferred\|open\|unhandled |

## Additions without a source

Spec clauses, scenarios and tasks that trace to no source ID or acknowledged decision, or "None".

## MVP check

```text
mvp: minimal|trim
kept:
- <addition> | needed by <ID> | simpler option rejected: <option and the requirement it fails>
cut:
- <addition removed during planning or review> | <why nothing needs it> | revisit when <event>
```

## Findings

| ID | Location | What would go wrong | Severity | Status |
| --- | --- | --- | --- | --- |

## Deferred and open

For each `deferred` row, who acknowledged it and where. For each `open` row, the question, its owner and the blocked tasks. Write "None" if there are none.
