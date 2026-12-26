# Resuming publication

Inspect the ledger, reviewed HEAD and base, worktree, remote branch, PR and linked items before repeating anything. A stored approval records history. Establish what the current conversation authorizes. Preserve unrelated work and every confirmed side effect.

| Observed state | Next action |
| --- | --- |
| Missing base or mismatched workspace | Recover the recorded target from provenance or the verified PR. Never infer it from the feature branch's upstream. Stop if evidence conflicts. |
| HEAD isn't the final HEAD of the latest build entry | Stop and recommend `build-workitem`. It reviews the new commits. |
| The destination or target branch moved, but HEAD didn't | Refresh the outgoing range and preview. An approval from this session still covers the same destination and target. |
| Publication was declined earlier (`kept-local`) | Treat this as a first publication. Recheck HEAD, the work item and the checks, then ask for approval, because a declined action stays declined. If `pushed` names a commit, verify it with `scripts/verify-push.py` and ask only for the PR and link. |
| Fixes or changed requirements were recorded and no newer build entry exists | Stop and recommend the recorded command, `build-workitem` or `plan-workitem`. |
| Push was rejected or its outcome is uncertain | Compare the actual destination ref with approved HEAD. Reconcile divergence before retrying. Never force or silently rebase. |
| Push succeeded but PR creation timed out | Verify the remote SHA and query all matching PRs. Record the existing PR if found. If lookup is incomplete, block retry. |
| PR exists but its link or description is missing | Reuse the verified ID and readiness state. Preview only the missing link or update with `scripts/update-pull-request.py` from `azure-devops`. Preserve a ready PR. |
| Required archive is pending after publication | Record the successful push and PR separately. Leave finalization pending for the user to resume in the build phase. Review any later commits as a new outgoing range. |

Keep a declined action distinct from a missing tool, permission, rejected request or unresolved outcome. Never recreate the branch, PR or archive to recover a missing later step.

## Complete record

Use the existing ledger for the end-to-end report. Keep the latest command phase distinct from the overall outcome. For an explicit consolidated report, include the following fields from all phases.

```text
work_item: <id and title>
status: implemented|published|kept-local|blocked
workspace: <absolute path and branch>
base: <repository, ref and recorded SHA>
pr_target: <repository and refs/heads/branch>
artifacts: <spec, graph, ledger, alignment table and change paths>
openspec:
  mode: <openspec or freeform, reason>
  changes: <names and planning roots>
  archive: <verified destination and sync result, pending reason or not applicable>
tasks:
- <ID, progress, SHA range, observed checks and gaps>
verification:
  tests: <commands, results and revision or gap>
  restore: <result or gap>
  build: <result or gap>
publication:
  pushed: <verified SHA, no or uncertain>
  pull_request: <URL and draft state, none or uncertain>
  work_item_link: <verified, missing, uncertain or not requested>
reviews: <spec, graph, task and final verdicts, independence and remaining findings>
optional_skills: <tools used or skipped and why>
open_risks: <owner acknowledgment gaps, pending gates and next action>
```

Use `implemented` for a completed local build awaiting a publication decision. Use `kept-local` when the user declined the push or the PR. A failed or uncertain write, missing prerequisite or pending required finalization leaves the overall outcome `blocked` even when a prior operation succeeded. A required archive can therefore leave the overall outcome `blocked` while the latest command entry says `published`. Mark `published` only with the verified remote tip, intended PR, correct link and completed required lifecycle.
