---
name: branch-integration
description: "Use when landing, merging, keeping or discarding a finished branch. For dependent PRs choose a stack workflow."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Branch Integration
  version: "4.0.0"
  summary: Honor the selected integration path, distinguish Git outcomes from verification, and preserve safe cleanup boundaries.
---

# Branch Integration

## Purpose

Land completed work through the already-selected integration path; do not reopen that decision with a menu. Preserve user-owned resources. When composed, return integration facts to the caller's report rather than another exact output block.

## Workflow

1. Check the exact tree before merging. Observed failures block a local merge. Use `debugging` and retain the branch.
2. Detect the environment: normal repo checkout, named-branch worktree, or detached HEAD (`git rev-parse --git-dir` vs `--git-common-dir`). Capture the workspace path now — later steps change directory. Read the worktree provenance record from `git-worktrees`: it MUST include origin, owner, creation time, absolute path, branch, and base branch. A matching path alone is insufficient. Missing, unknown, user-owned, or host-managed provenance means cleanup is preserved, not attempted.
3. Honor an explicit merge/PR/keep route selected by the user or active caller. If genuinely unresolved, ask the user to choose among viable local merge, PR, or keep paths. Detached HEAD offers PR or keep, not local merge. Never offer discard unprompted or substitute a new route when the selected one is blocked. For a dependent PR stack, hand off any mutation to the stack provider below. Preserve the stack if the provider is unavailable.
4. Resolve the base from provenance, plan, conversation, and verified repository evidence when the selected action needs it. An already-selected keep needs no base decision: report an unknown base without blocking preservation.
5. Execute the selected path:
   - Merge locally only for the selected branch and base. Protect dirty checkouts and unexpected history. Switch to the confirmed base, update it safely, merge, and run the merged-result checks. If checks fail after Git merged successfully, report the actual merge as `merged` with failed verification and blocked cleanup; do not pretend the merge did not happen or auto-revert it. A selected skip yields `merged` with unverified evidence. Only a green merged result and specific cleanup authorization permit local-merge cleanup.
   - Pull request: preview the exact remote, outgoing commits, target, and PR payload with `pr-body` and the repo template. Collect missing push/PR approvals together, recorded separately. If no working agreement is loaded, show the planned external writes once and ask. The approval covers the same workflow on the same target for this session, including new commits and text. Ask again for another target, a new kind of action or anything destructive. Push normally (from detached HEAD, push `HEAD` to an authorized new named branch), create or reuse the verified PR, and read back its fields and remote tip. Disclose verification gaps; never report them as passing or silently mark a draft ready. Keep the worktree for feedback.
   - Keep as-is: report branch name and workspace path; change nothing. Do not require tests or another confirmation merely to preserve work.
   - Discard (only after an explicit typed `discard` confirmation): show the exact branch, commits, workspace, and consequences first. In a normal checkout, run `git status --short`; if staged, modified, or untracked paths exist, do not switch, delete, or reset. Preserve the checkout and ask the user for a needed commit/move/delete decision; each resulting operation still needs its grant. In a clean normal checkout, switch only to the confirmed base, verify it is clean, then delete the feature branch. If switching or cleanliness verification is blocked, preserve both branch and worktree.
6. Clean up (authorized local-merge cleanup and confirmed discard only): remove a worktree with `git worktree remove` plus `git worktree prune` only when complete provenance proves this workflow created it, wherever it is. First compare the record with `git worktree list --porcelain` from the main checkout: the absolute path, the branch and the repository must all match. Leave the worktree in place if something differs, if the owner is unknown, the user or the host, or if `git status --short` shows changes there. If modified or untracked files prevent removal, never use `--force`; show them and resolve any needed preservation decision with the user. A blocked cleanup does not erase a successful merge or authorize deletion elsewhere.

## Output Contract

Use these fields when standalone; when composed, contribute them to the caller's report:

```text
status: merged|pr-opened|kept|discarded|blocked
base_branch: <established base, or unknown — not needed for keep>
evidence:
- command: <test suite or merge command run>
  result: <observed output>
integration:
  path: <merge | pull request | keep | discard>
  detail: <observed merge commit, verified PR URL, partial action, or preserved locations>
verification: verified|unverified|failed|not-applicable — <exact-tree evidence or gap>
cleanup:
- <worktree removed / preserved and why; include provenance decision>
open_risks:
- <remaining items, or "none">
```

`status` MUST be one of the five listed values and describe the observed integration outcome, not the test verdict. `merged` requires a confirmed successful Git merge; report merged-result verification independently, including failures or an explicit skip. `blocked` means the selected integration action did not complete; include any partial writes. `discarded` requires typed confirmation and observed completion of the authorized discard, including a clean confirmed-base checkout before normal-checkout branch deletion. Preserved/blocked deletions are not a completed discard. User work must be preserved. Never claim verified integration from unrun checks.

## Handoffs

- Hand off history surgery, push safeguards, or conflict-heavy merges to `git-planning`.
- Use `pr-body` for the PR payload, preserving the caller's report.
- Use `gh-stack` on GitHub with stacked PR support enabled. Use `git-stack` for Azure DevOps, plain Git or GitHub without that support. Verify the forge and feature first.
- Hand off failing suites or failing merged results to `debugging`.
- Hand off incoming feedback on the opened PR to `review-response`.

## Error Handling

1. Confirm the merge target and check the merged result by default. After a successful merge, failed or unrun verification blocks cleanup and verified claims, not the factual `merged` status; preserve branch/worktree and route failures to `debugging`.
2. If a push is rejected, investigate with `git-planning`; never infer force-push permission from the original publication grant.
3. If the user asks to discard the work, confirm first with the exact consequences (branch, commit list, worktree path) and require the typed word `discard` before deleting. In a normal checkout, preserve any staged, modified, or untracked paths; only a clean checkout may switch to the confirmed base and force-delete the branch.
4. Refused worktree removal follows the preservation decision and grant checks in steps 5–6; never force removal or relocate user files automatically.
5. Unresolved base identity blocks merging until the user resolves it. Missing creation provenance prevents cleanup without blocking an otherwise authorized integration.

## Validation Checklist

- [ ] The base branch was established from evidence or a real clarification, not guessed.
- [ ] An already-selected integration route was honored without a mandatory menu; detached HEAD was not offered local merge.

- [ ] Normal-checkout discard checked status before switching, preserved user work, and deleted a branch only from a clean confirmed base.
- [ ] Actual merge outcome and merged-result verification were reported separately; failed/unrun checks prevented local-merge cleanup.
- [ ] Cleanup removed only clean worktrees whose recorded path, branch and repository matched and that this workflow created; unknown, user, or host ownership was preserved.
- [ ] A refused worktree removal was escalated with the file list, never forced.
