---
name: branch-integration
description: Honor or resolve how completed implementation work lands, then execute the authorized merge, pull request, keep, or explicitly requested discard path. Use when implementation is ready for integration; preserve verification gaps separately from actual Git outcomes and clean up only with proven ownership. Do not use to diagnose failing tests (use debugging), plan history or rebases (use git-planning), manage stacked PRs (use gh-stack or git-stack), or establish completion proof (use verification-before-completion).
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Branch Integration
  version: "2.1.0"
  summary: Honor the selected integration path, distinguish Git outcomes from verification, and preserve safe cleanup boundaries.
---

# Branch Integration

## Purpose

Land completed work through the already-selected integration path; do not reopen that decision with a menu. Use `workflow-authorization` for matching grants and `clarify-change` only when integration intent remains unresolved after inspection. Verify claims with `verification-before-completion` and clean up only authorized, workflow-owned resources. When composed, return integration facts to the caller's report rather than another exact output block.

## Workflow

1. Assess evidence for the exact tree with `verification-before-completion`. Reuse applicable explicit test/build/restore grants; do not demand a new grant merely because integration began. Run requested checks only within that scope, including implicit command operations. Report unrun checks as unverified, never green. Observed failures block a local merge; use `debugging`. Keeping work or a separately authorized draft PR with disclosed gaps need not pretend the suite passed.
2. Detect the environment: normal repo checkout, named-branch worktree, or detached HEAD (`git rev-parse --git-dir` vs `--git-common-dir`). Capture the workspace path now — later steps change directory. Read the worktree provenance record from `git-worktrees`: it MUST include origin, owner, creation time, absolute path, branch, and base branch. A matching path alone is insufficient. Missing, unknown, user-owned, or host-managed provenance means cleanup is preserved, not attempted.
3. Honor an explicit merge/PR/keep route selected by the user or active caller. If genuinely unresolved, use `clarify-change` to choose among viable local merge, PR, or keep paths. Detached HEAD offers PR or keep, not local merge. Never offer discard unprompted or substitute a new route when the selected one is blocked. Before a mutation to a detected dependent-PR stack, resolve `stack.manage` through `skill-routing` and return the provider handoff instead of applying the single-branch paths below; an unavailable provider blocks that mutation, not preservation. An explicit keep-as-is needs no provider lookup. Route selection is not blanket side-effect permission; collect only missing action grants through `workflow-authorization`.
4. Resolve the base from provenance, plan, conversation, and verified repository evidence when the selected action needs it. Use `clarify-change` only if it remains missing or conflicting; never guess or infer it from the feature branch's push upstream. An already-selected keep needs no base decision: report an unknown base without blocking preservation.
5. Execute the selected path:
   - Merge locally: before switching, updating the base, or merging, establish the exact merge grant and either applicable merged-result test/build/restore grants or an explicit skip-and-report decision. Reuse matching grants, including one covering both pre-merge and merged-result checks; do not require a separate ritual approval. If a real skip decision remains, use `clarify-change`; collect related missing permissions once. Protect dirty checkouts and unexpected history. Switch to the confirmed base, update it safely, merge, and run the authorized merged-result checks. If checks fail after Git merged successfully, report the actual merge as `merged` with failed verification and blocked cleanup; do not pretend the merge did not happen or auto-revert it. A selected skip yields `merged` with unverified evidence. Only a green merged result and specific cleanup authorization permit local-merge cleanup.
   - Pull request: preview the exact remote, outgoing commits, target, and PR payload with `pr-body` and the repo template. Reuse matching grants or collect missing push/PR actions together, recorded separately. Push normally (from detached HEAD, push `HEAD` to an authorized new named branch), create or reuse the verified PR, and read back its fields and remote tip. Disclose verification gaps; never report them as passing or silently mark a draft ready. Keep the worktree for feedback.
   - Keep as-is: report branch name and workspace path; change nothing. Do not require tests or another confirmation merely to preserve work.
   - Discard (only after an explicit typed `discard` confirmation): show the exact branch, commits, workspace, and consequences first. In a normal checkout, run `git status --short`; if staged, modified, or untracked paths exist, do not switch, delete, or reset. Preserve the checkout and use `clarify-change` for a needed commit/move/delete decision; each resulting operation still needs its grant. In a clean normal checkout, switch only to the confirmed base, verify it is clean, then delete the feature branch. If switching or cleanliness verification is blocked, preserve both branch and worktree.
6. Clean up (authorized local-merge cleanup and confirmed discard only): remove a worktree with `git worktree remove` plus `git worktree prune` only when complete provenance proves this workflow created it and its path is under a project-local `.worktrees/` or `worktrees/` directory. Otherwise leave it in place. If modified or untracked files prevent removal, never use `--force`; show them and resolve any needed preservation decision through `clarify-change`. A blocked cleanup does not erase a successful merge or authorize deletion elsewhere.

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

- Use `workflow-authorization` for scoped operation grants and `clarify-change` for genuinely unresolved integration, base, skip, or preservation decisions.
- Hand off completion-proof and evidence-gate requirements to `verification-before-completion`.
- Hand off history surgery, push safeguards, or conflict-heavy merges to `git-planning`.
- Use `pr-body` for the PR payload, preserving the caller's report.
- Use `skill-routing` with `stack.manage` and established forge context for a stack-management handoff; return its selection without treating it as integration or execution permission.
- Hand off failing suites or failing merged results to `debugging`.
- Hand off incoming feedback on the opened PR to `review-response`.

## Error Handling

1. Missing merge authority or a merged-result test/skip decision blocks switching and merging. After a successful merge, failed or unrun verification blocks cleanup and verified claims, not the factual `merged` status; preserve branch/worktree and route failures to `debugging`.
2. If a push is rejected, investigate with `git-planning`; never infer force-push permission from the original publication grant.
3. If the user asks to discard the work, confirm first with the exact consequences (branch, commit list, worktree path) and require the typed word `discard` before deleting. In a normal checkout, preserve any staged, modified, or untracked paths; only a clean checkout may switch to the confirmed base and force-delete the branch.
4. Refused worktree removal follows the preservation decision and grant checks in steps 5–6; never force removal or relocate user files automatically.
5. Unresolved base identity blocks merging until `clarify-change` resolves it. Missing creation provenance preserves cleanup without blocking an otherwise authorized integration.

## Validation Checklist

- [ ] Applicable verification grants were reused; missing operations were collected once and unrun checks stayed unverified.
- [ ] The base branch was established from evidence or a real clarification, not guessed.
- [ ] An already-selected integration route was honored without a mandatory menu; detached HEAD was not offered local merge.
- [ ] Only unresolved route decisions used `clarify-change`; discard was never offered unprompted.
- [ ] Normal-checkout discard checked status before switching, preserved user work, and deleted a branch only from a clean confirmed base.
- [ ] Actual merge outcome and merged-result verification were reported separately; failed/unrun checks prevented local-merge cleanup.
- [ ] Cleanup removed only worktrees created by this workflow under `.worktrees/` or `worktrees/`; unknown, user, or host ownership was preserved.
- [ ] A refused worktree removal was escalated with the file list, never forced.
