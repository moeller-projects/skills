# State and artifacts

## Paths and ownership

Use the selected implementation workspace as the root, not the original checkout or installed skill directory. Read existing artifacts first; make targeted revisions within the authorized scope and preserve user-owned content. A wholesale replacement or newly expanded scope needs its applicable grant/decision through the canonical primitives. Ledger updates append observed state rather than replacing history.

| Artifact | Default location | Authority |
|---|---|---|
| ADO normalized handoff | OS temp directory, unique work-item filename | Source snapshot only; do not commit sensitive payloads. |
| Freeform spec | `specs/work-item-<id>.md` | Reconciled behavior/scope, subordinate to authoritative source requirements. |
| Task graph | `.lukas/tasks-<id>.md` | Task definitions, dependencies, done conditions, estimates. |
| Execution ledger | `.lukas/ledger-<id>.md` | Observed progress, approvals, provenance, rulings, evidence. |
| OpenSpec change | Selected change path resolved from CLI/repo policy | Reconciled capability deltas and official lifecycle artifacts. |

Keep normalized data only as long as needed. Record retrieval time and source work-item/PR identity without secrets or raw comments. If temp data disappears on resume, refetch rather than inventing it. Compare changed source snapshots through `work-item-alignment`; reopen only affected scope decisions, evidence, and operation grants.

Follow repository policy on committing specs. Local handoffs/ledgers are not implicitly code-commit contents: check whether `.lukas/` is ignored and exclude local state from staging if not. Prefer safe external/temp storage allowed by policy and the existing grant when repo-local state is unsuitable, recording absolute paths. Do not manufacture an ignore-file change or location-confirmation round; a required configuration change follows `workflow-authorization`. Never put credentials in any artifact.

## Ledger contents

Record these fields as they become known:

- Work-item ID, verified ADO organization/project/repository and resolution basis, optional PR context, fetch timestamp, normalization status, and unresolved data gaps/dependent blockers.
- Current phase; spec/graph paths and revisions; settled direction/IN/OUT scope, decision rationale, and unresolved questions.
- The complete table from `work-item-alignment`: source snapshot/revision, requirement/criterion IDs, spec/task/code/check mappings, per-row implementation/verification gaps, and reverse scope mapping. Record creator/delegated-owner identity and attributable acknowledgment of each scope delta; an operator's decision is not automatically owner acknowledgment.
- Output-mode selection and availability evidence; exact OpenSpec change names, selected store/planning root, resolved paths, and whether each change was created by this run or pre-existing. Record verification, sync/archive decisions, resulting archive paths, finalization commits, and publication evidence.
- Base repository, remote/ref, start SHA, PR target repository/ref, working branch, and explicit push remote/destination.
- Complete workspace provenance from `git-worktrees`, including origin, owner, creation time, absolute path, branch, and base.
- The compact authorization record from `workflow-authorization`: operation, target, limits/revision/payload, granted/declined/missing, and current-conversation source. A combined answer can cover related operations, but tests, restore/install, build, creation, commits, push, and PR/link writes remain separately recorded.
- Material user decisions and required official/repository lifecycle gates, not controller A/B/C or per-slice approvals. Record the single publication preview and each exact push/PR/link action grant independently, including exclusions and changed-action invalidation.
- Per-task status, full commit SHAs/ranges, review verdict, observed evidence or verification gap; rulings on plan defects with rationale and cost if wrong.
- Final whole-branch review, publication preview, approved HEAD SHA, verified remote SHA, PR ID/URL, draft state, work-item link, and any partial failure.

The ledger is also the complete controller output record; contribute primitive results there rather than creating duplicate phase reports. Human delivery follows `concise-output`; exact publication previews and material gaps remain visible.

The todo list is a live projection of task progress, not an independent plan or approval record. Keep task IDs stable. Do not mark implementation complete when only a stub exists, or verification complete when it was not run. A reviewed implementation can be recorded separately from unauthorized verification.

## OpenSpec mode

### Selection and initialization

Resolve the mode before authoring. OpenSpec is available when the CLI is usable and the selected repository or explicitly selected store has an initialized planning root. Read the installed official OpenSpec skill before lifecycle operations when available; otherwise inspect the installed CLI's help for supported commands. Use the project/store checks (`openspec list --json` and the returned `root`); keep selected-root flags such as `--store <id>` on all applicable subsequent commands. CLI installation or an installed skill alone does not establish project availability.

Default to OpenSpec whenever those checks succeed. Honor explicit freeform output unless repository policy requires OpenSpec. If no CLI/root is available and OpenSpec was neither explicitly requested nor required, use freeform and record the reason. An explicit OpenSpec request or repository requirement instead uses `clarify-change` for the setup, store-selection, or allowed-fallback decision; setup side effects still need their own applicable grant. Malformed configuration, unresolved declared stores, and ambiguous roots are blockers, not permission to silently fall back. Never install the CLI, run `openspec init`, or create a root as a side effect without consent.

Inspect existing specs/active changes in the resolved root. Create a focused kebab-case change including the work-item ID where convention permits, using official `openspec-new-change` or supported `openspec new change <name>`. Preserve the chosen workflow's mandatory stop points, including a new-change workflow that stops after scaffolding; do not silently substitute CLI paths to evade a gate. Reuse a pre-existing change only with established work-item association and valid selection/authority; use `clarify-change` for unresolved selection, never bulk-adopt active changes. Record ownership before writing.

Use `spec-writing` only for authoring/serialization. Inspect `openspec status --change <name> --json` and `openspec instructions <artifact> --change <name> --json` for the selected initialized change. Resolved planning-home, change-root, artifact, schema, and template paths are authoritative; do not assume repo-local paths or handcraft artifacts that contradict them. Preserve official workflow stop points and repository gates; this controller adds no routine spec/task approval checkpoints.

The task graph remains the source for task definitions. Derive `tasks.md` one-way using stable task IDs; this is a real task checklist after planning, not an implementation stub. Apply progress may be reflected in checklist markers without making them a second task-definition source. Preserve completed markers only when commits/evidence support them, and leave unexecuted verification unchecked. Reconcile material scope decisions and owner acknowledgment first, then update the graph and derived checklist; renew only affected grants. Never regenerate away externally recorded apply progress without reconciling it.

### Finalization: verify and archive before final publication when allowed

Lifecycle work belongs to official OpenSpec workflows. Follow target-repository requirements for apply/verify. Route actual user choices at required gates through `clarify-change`, preserving their required checks, options, and meaning; permission requests remain with `workflow-authorization`. Do not replace a mandatory gate with an automatic read-back. If a step requires separate human invocation, stop there and recommend the exact named change/step rather than chaining another user-invoked orchestrator.

After settled implementation and final review, prefer finalizing every created change locally before the final publication preview, using recorded names/roots. Official verify/archive does not inherently require a pushed branch or PR, but obey any installed workflow or target-repository ordering requirement. Required publication-first or separate-human-invocation gates remain pending phases, not reasons to waive the lifecycle. Never archive unrelated/pre-existing changes without their specific grant. No created changes means not applicable; blocked/interrupted implementation leaves its changes active.

Choose verification and archive paths independently before executing the steps below. Prefer each official skill when available; its CLI fallback is an alternative, not an additional lifecycle action. Never run both archive paths for the same change.

1. Inspect the installed CLI's supported change-validation operation through `workflow-authorization`, then run its static validation for the exact change within the user's scope; any additional covered operation still needs its own grant. Use official `openspec-verify-change` for semantic verification when available; otherwise disclose `semantic verification unavailable`, never substitute syntax validation for implementation correctness. Required semantic verification blocks if unavailable; otherwise preserve the archive workflow's own checks/confirmations without inventing an additional controller approval. Respect separate test/build/restore grants and never mark unrun tasks complete. Resolve critical findings/validation failures; disclose warnings and evidence gaps.
2. Before any sync/archive mutation, apply `work-item-alignment`'s source-freshness and scope-owner gates to the proposed capability/spec deltas. Establish those deltas through the official workflow's assessment or read-only comparison of the selected change and target specs; do not invent a CLI preview flag. Missing scope evidence or required creator/delegated-owner acknowledgment blocks that mutation, not just its later commit or push. Then execute exactly one archive path:
   - **Official skill available:** Use `openspec-archive-change`, including its sync assessment, prompts, completion checks, and collision handling. If it calls for sync, use official `openspec-sync-specs` synchronously and wait for its verification before archival. If that required sync workflow is unavailable, stop before archival; do not switch archive paths to bypass the blocker. Do not copy those procedures into this controller or bypass their confirmations.
   - **Archive skill unavailable:** Inspect installed `openspec --help` and `openspec archive --help`, then use the supported official `openspec archive <name>` command and its checks/prompts. Do not invent flags, force completion, suppress validation, or replace the lifecycle with an ad-hoc move/delete. If no supported path is available, report finalization blocked.
3. Verify the resolved archive destination and active-change state, and record sync outcome and warnings in the ledger. On timeout or uncertain outcome, inspect both before retrying. Resume from the actual lifecycle state; never archive twice.
4. Automatically review resulting main-spec/archive diffs and commit owned changes under the applicable commit grant following `git-planning`. Include those commits in the final publication preview when lifecycle ordering permits. If policy required earlier publication, disclose the remaining finalization range and collect only its missing push/PR-update grants together, recorded per action; read back the final remote tip/PR. Never claim a published branch is final while archival changes remain unpublished. For keep-local, retain reviewed local commits. External planning stores follow their own scoped commit/publication grants; an implementation-repository push does not publish store changes.

Finalization is not permission to merge the PR or close the work item. Before archival succeeds, report a declined, blocked, or policy-deferred archive as pending and preserve the active change. After archival succeeds, preserve the verified archive and record any outstanding commit/publication operation separately; resume that operation without archiving again. For an uncertain archive outcome, reconcile active and archive state before choosing either recovery path. Report the exact next action and do not claim the end-to-end workflow is complete while finalization remains pending.

## Resume and invalidation

Read the ledger, reconciled spec/graph, current Git status/log, remote branch, and PR state before acting. Match recorded task SHAs to actual history; absent/unreachable commits are a discrepancy to resolve, not permission to repeat work blindly.

Apply `workflow-authorization`'s conversation/scope rules: a ledger records authority but cannot grant it, and matching current-conversation grants are reused. Reconcile source/spec changes through `work-item-alignment`; changed requirements reopen only affected scope decisions, planning, and evidence. Changed HEAD/destination affects the push action; changed PR body/target/link affects its API action. Request related missing grants once and preserve unchanged independent actions.

If the recorded base cannot be recovered, use `clarify-change`. Never infer it from the feature branch's upstream. When publication partly succeeded, keep the actual remote/PR identity in the ledger and resume from the missing operation, not from creating another branch or PR.
