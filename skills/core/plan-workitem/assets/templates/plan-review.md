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

One row for each requirement and criterion in the work item, and for each limit that a linked item sets for it.

| ID | The work item asks for | Spec clause | Task | Planned check | Result |
| --- | --- | --- | --- | --- | --- |
| <456-AC1> | <Support agents can't export> | <export/spec.md, "Access"> | <T-02> | <Export as support agent returns 403> | covered\|deferred\|open\|unhandled |

## Additions without a source

Every `unsupported` spec clause, scenario and task, or "None".

## MVP check

The complete output block from `mvp-scope` for the finished files.

## Findings

| ID | Location | What would go wrong | Severity | Status |
| --- | --- | --- | --- | --- |

## Deferred and open

For each `deferred` row, who acknowledged it and where. For each `open` row, the question, its owner and the blocked tasks. Write "None" if there are none.
