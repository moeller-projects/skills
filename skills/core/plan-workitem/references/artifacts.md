# State and artifacts

## Paths and ownership

Use the selected implementation workspace as the root, not the original checkout or installed skill directory. Read existing artifacts first; make targeted revisions within the authorized scope and preserve user-owned content. Resolve changes in scope before replacing existing artifacts. Append observed state to the ledger.

| Artifact | Default location | Authority |
|---|---|---|
| ADO normalized handoff | OS temp directory, unique work-item filename | Source snapshot only; do not commit sensitive payloads. |
| Freeform spec | `specs/work-item-<id>.md` | Reconciled behavior/scope, subordinate to authoritative source requirements. |
| Task graph | `.lukas/tasks-<id>.md` | Task definitions, dependencies, done conditions, estimates. |
| Plan review | `.lukas/plan-review-<id>.md` | Latest comparison of the finished plan with the work item. |
| Change review | `.lukas/change-review-<id>.md` | Latest `review-workitem-change` report on the built code. |
| PR text | `.lukas/pr-body-<id>.md` | Body that `publish-workitem` last sent, to recognize later edits by hand. |
| Execution ledger | `.lukas/ledger-<id>.md` | Observed progress, approvals, provenance, rulings, evidence. |
| OpenSpec change | Selected change path resolved from CLI/repo policy | Reconciled capability deltas and official lifecycle artifacts. |

Keep normalized data only as long as needed. Record retrieval time and source work-item/PR identity without secrets or raw comments. If temp data disappears on resume, refetch rather than inventing it. Compare changed source snapshots through `work-item-alignment`; reopen only affected scope decisions, evidence, and operation grants.

Record `spec_commit: include|local-only` in the ledger. Use `include` for spec and OpenSpec files in this repository unless its policy keeps them out of commits. Planning itself commits nothing, except for a merge that the user approved. `build-workitem` commits an included spec before the first slice. List every path that stays local so later commands expect it in the working tree. An external OpenSpec store follows its own commit rules. Local handoffs/ledgers are not implicitly code-commit contents: check whether `.lukas/` is ignored and exclude local state from staging if not. If the workspace can't hold local state, keep the ledger, task graph, plan review and local-only spec in a durable directory outside it that policy allows. Never use a temp directory for them, because the build can start days later. Report the absolute ledger path, since later commands need it. Do not manufacture an ignore-file change or location-confirmation round; a required configuration change requires approval. Never put credentials in any artifact.

## Ledger

Start a new ledger from `assets/templates/ledger.md`. `build-workitem` and `publish-workitem` append their own entries under the same kind of heading, so one file carries the whole record.

Fill each field as it becomes known and write `unknown` for one you could not establish. An approval in an earlier entry is history and cannot authorize a new session. An operator's decision is not the work-item owner's acknowledgment. Keep task IDs stable across entries.

## Resume planning

Check the work item, source revision, ledger path and actual checkout before adopting a plan. Reconcile the current spec, graph and any OpenSpec checklist with the latest approved scope. Preserve existing work and completed tasks. If requirements changed, flag only affected tasks, tests, reviews and downstream approvals as stale. Resolve a missing base from recorded evidence or the verified PR target, never from a feature branch's upstream.

A task that waited on another work item is free only when that item's code is in this workspace. Its closed state doesn't prove that. Take the merge commit from its PR and run `git merge-base --is-ancestor <commit> HEAD`. If the code is only on the target branch, keep the task in `blocked_tasks`, show the exact merge command and ask. After a yes, merge it and record the new HEAD.

When an open question has been answered, record the answer and who gave it. Update the affected clauses and tasks, and take those tasks out of `blocked_tasks`. If the owner chose to defer the requirement, cite that, mark it `deferred` in the review, list it under OUT and remove its spec clauses and open tasks. Otherwise the archive would describe behavior that doesn't exist. If that empties an OpenSpec change this workflow created, delete the change and record it. Then review the complete plan again.

If tasks are already built, keep them and their commits. Add a new task for changed behavior instead of reopening a finished one. If the ticket dropped a requirement that is already built, add a task that takes the code out. Both tasks then cite the ticket revision that dropped it as their source, for example `456 rev 12, AC3 removed`.

Append a new entry even if a blocker interrupted planning.
