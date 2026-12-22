# Resuming an interrupted build

1. Read the latest ledger entries, accepted spec, task graph and recorded rulings. Check the exact worktree, base, current status, staged and untracked paths, log and any existing PR. Preserve unrelated work. If the recorded base is missing, recover it from provenance or the verified target. Stop on unresolved conflicts.
2. Check each recorded SHA for reachability and inspect the actual diff. An amended, missing or cherry-picked commit requires reconciliation. Never replay a task solely because its hash changed. Keep substantive partial edits and finish only the missing behavior.
3. Refresh the work item. Map changed requirements to the affected tasks, interfaces, approvals, checks and review results. Reopen only those decisions. A ledger entry cannot substitute for current consent or source-owner acknowledgment.
4. Resume at the first incomplete, unblocked task. A stub is incomplete. Preserve distinctions between implemented, reviewed and verified work. Record exact inputs, revision and gaps. Rerun stale checks after the last relevant change.
5. For an interrupted OpenSpec archive, inspect the active change and archive destination first. Preserve a completed archive and finish only missing review or commits. For required post-publication finalization, record the new outgoing range and leave any resulting publication to the user's next command.
