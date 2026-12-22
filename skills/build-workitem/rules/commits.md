# Work-item commit boundaries

Keep each commit usable with its related tests and documentation. A slice may warrant several independently reviewable commits. Do not split it merely to meet a size target. Inspect the staged diff and select only owned paths or hunks. Exclude local ledgers, temporary handoffs, raw comments and task graphs.

Use project conventions for task IDs and a Conventional Commit subject. For example,

```text
fix(checkout): reject expired delivery slots

Task: T-03
Refs: AB#12345
```

Add the breaking-change footer when applicable. Put review corrections in focused follow-up commits with the finding ID. Do not amend user commits, rewrite published history or squash a completed series without explicit direction.

Capture the resulting full SHA or range for each task. Check the remaining worktree for omitted fixes before the final review. Record any uncommitted or blocked change separately.
