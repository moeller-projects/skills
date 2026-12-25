# State and artifacts

## Paths and ownership

Use the selected implementation workspace as the root, not the original checkout or installed skill directory. Read existing artifacts first; make targeted revisions within the authorized scope and preserve user-owned content. Resolve changes in scope before replacing existing artifacts. Append observed state to the ledger.

| Artifact | Default location | Authority |
|---|---|---|
| ADO normalized handoff | OS temp directory, unique work-item filename | Source snapshot only; do not commit sensitive payloads. |
| Freeform spec | `specs/work-item-<id>.md` | Reconciled behavior/scope, subordinate to authoritative source requirements. |
| Task graph | `.lukas/tasks-<id>.md` | Task definitions, dependencies, done conditions, estimates. |
| Execution ledger | `.lukas/ledger-<id>.md` | Observed progress, approvals, provenance, rulings, evidence. |
| OpenSpec change | Selected change path resolved from CLI/repo policy | Reconciled capability deltas and official lifecycle artifacts. |

Keep normalized data only as long as needed. Record retrieval time and source work-item/PR identity without secrets or raw comments. If temp data disappears on resume, refetch rather than inventing it. Compare changed source snapshots through `work-item-alignment`; reopen only affected scope decisions, evidence, and operation grants.

Record `spec_commit: include|local-only` in the ledger. Use `include` for spec and OpenSpec files in this repository unless its policy keeps them out of commits. Planning itself commits nothing. `build-workitem` commits an included spec before the first slice. List every path that stays local so later commands expect it in the working tree. An external OpenSpec store follows its own commit rules. Local handoffs/ledgers are not implicitly code-commit contents: check whether `.lukas/` is ignored and exclude local state from staging if not. Prefer safe external/temp storage allowed by policy and the existing grant when repo-local state is unsuitable, recording absolute paths. Do not manufacture an ignore-file change or location-confirmation round; a required configuration change requires approval. Never put credentials in any artifact.

## Ledger contents

Record these fields as they become known:

- Work-item ID, verified ADO organization/project/repository and resolution basis, optional PR context, fetch timestamp, normalization status, and unresolved data gaps/dependent blockers.
- Current phase; spec/graph paths and revisions; settled direction/IN/OUT scope, decision rationale, and unresolved questions.
- The complete table from `work-item-alignment`: source snapshot/revision, requirement/criterion IDs, spec/task/code/check mappings, per-row implementation/verification gaps, and reverse scope mapping. Record creator/delegated-owner identity and attributable acknowledgment of each scope delta; an operator's decision is not automatically owner acknowledgment.
- Output-mode selection and availability evidence; exact OpenSpec change names, selected store/planning root, resolved paths, and whether each change was created by this run or pre-existing. Record verification, sync/archive decisions, resulting archive paths, finalization commits, and publication evidence.
- Base repository, remote/ref, start SHA, PR target repository/ref, working branch, and explicit push remote/destination.
- Complete workspace provenance from `git-worktrees`, including origin, owner, creation time, absolute path, branch, and base.
- Record each action, target, limits, revision or payload, decision (granted, declined or missing) and source in the current conversation. Preserve exclusions. Past entries cannot authorize a new session.
- Material choices, rationale and required lifecycle gates. Keep push, PR and link decisions separate even when approved in one preview.
- Per-task status, full commit SHAs/ranges, review verdict, observed evidence or verification gap; rulings on plan defects with rationale and cost if wrong.
- Final whole-branch review, publication preview, approved HEAD SHA, verified remote SHA, PR ID/URL, draft state, work-item link, and any partial failure.

The ledger carries the complete record across commands.

The todo list is a live projection of task progress, not an independent plan or approval record. Keep task IDs stable. Do not mark implementation complete when only a stub exists, or verification complete when it was not run. A reviewed implementation can be recorded separately from unobserved checks.

## Resume planning

Check the work item, source revision, ledger path and actual checkout before adopting a plan. Reconcile the current spec, graph and any OpenSpec checklist with the latest approved scope. Preserve existing work and completed tasks. If requirements changed, flag only affected tasks, tests, reviews and downstream approvals as stale. Resolve a missing base from recorded evidence or the verified PR target, never from a feature branch's upstream.

Record the spec and graph review rounds, independence, unresolved findings, approved exclusions, optional tools used or skipped and the first unresolved step. Append a new phase entry even if a blocker interrupted planning. Keep earlier phase history available for reconciliation.
