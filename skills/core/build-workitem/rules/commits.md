# Work-item commit boundaries

Keep each commit usable with its related tests and documentation. A slice may warrant several independently reviewable commits. Do not split it merely to meet a size target. Inspect the staged diff and select only owned paths or hunks. Exclude local ledgers, plan and change reviews, temporary handoffs, raw comments and task graphs.

The ledger's `spec_commit` field covers the spec or OpenSpec change. With `include`, commit those files on their own before the first slice, for example `docs(checkout): specify delivery slot expiry`. With `include`, also commit the ticked boxes in an OpenSpec `tasks.md` together with the slice that earned them. The excluded task graph is only the one in `.lukas/`. With `local-only`, leave them unstaged. If an older ledger lacks the field, follow repository policy and record the choice.

Use project conventions for task IDs and a Conventional Commit subject. For example,

```text
fix(checkout): reject expired delivery slots

Task: T-03
Refs: #12345
```

Azure Repos links a commit through `#<id>`. The `AB#<id>` form works only for code hosted on GitHub. Don't put a word like "fixes" before the ID, because it can change the work item's state.

A commit hook, such as a formatter, can rewrite a file whose hash is in the plan review. Check that only the layout changed, then record the path and new hash in the build entry. The next run would otherwise stop on it.

Add the breaking-change footer when applicable. Put review corrections in focused follow-up commits with the finding ID. Do not amend user commits, rewrite published history or squash a completed series without explicit direction.

Capture the resulting full SHA or range for each task. Check the remaining worktree for omitted fixes before the final review. Record any uncommitted or blocked change separately.
