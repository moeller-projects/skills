# Branch and publication safety

## Tool selection

Use `azure-devops` for the normalized handoff consumed by `spec-writing`; do not manufacture its producer envelope from ad-hoc CLI output. Prefer the CLI for supplementary ADO reads and approved draft-PR/link operations. Keep local branch creation, commits, and pushes in Git.

For same-repository creation without the CLI, run this preview from the installed `azure-devops` directory. Take the target from `pr_target` in the ledger, not from `base`, which can be a remote-tracking ref. Add `--confirm` only for the approved payload. For an existing PR use `scripts/update-pull-request.py` from the same directory, once with `--description-file` and, only if the link is missing, once with `--work-item-id`.

```text
python scripts/create-pull-request.py --organization <org> --project <project> --repository-id <repo-id> --source-branch <work-branch> --target-branch <branch in pr_target> --title '<title>' --description-file <body-file> --draft --work-item-id <id>
```

The title and body can hold text from the ticket, and a shell runs backticks and `$(...)` inside double quotes. Write the approved body to `pr-body-<id>.md` in the ledger's directory with your file tool, not with `echo` or a heredoc, and leave it unchanged until the next publication. Put the title in single quotes and use no apostrophe in it.

`skill://humanizer` is an optional installed prose skill, not a bundled dependency. Read it before use; use embedded mode for PR text and file mode for docs. Preserve IDs, refs, SHAs, code, commands, links, evidence, requirements, and MUST/SHALL strength. Apply it before approvals; a semantic edit afterward requires renewed approval. Report unavailable optional skills without claiming they ran.

## Publication action plan

Before the single publication approval, automatically verify current source/target identity, remote state, and lifecycle phase. Run `scripts/verify-push.py <remote> <branch> <approved-sha> --before-push` and stop if it fails. Stop too if its destination and `pr_target` name different repositories. That is a fork, and this workflow doesn't support forks. Tell the user to push to the main repository or to publish by hand. Otherwise show:

- Work item, verified source repository, current local HEAD SHA, and the destination and present commit that the check printed.
- Outgoing commits and whole-branch diff against the recorded PR target, including any commits not produced by this workflow. Unrelated commits must be resolved before publication; never silently publish them.
- Whether the branch still merges cleanly. Fetch the target and run `git merge-tree --write-tree --name-only --no-messages <target ref> <approved-sha>`. Exit code 0 means that it does. After a conflict the files follow the tree ID in the first line. With only an error, or a Git version before 2.38, say that this wasn't checked. A conflict doesn't block a draft, but the user should know it before they approve.
- Base repository and actual target branch, draft state, PR title/body, and work-item-link action.
- Tests, restore, and build actually run, known failures, unrun verification, and review verdicts.
- Requirement/criterion fulfillment, current source freshness, and owner-acknowledgment evidence from `work-item-alignment`.
- Finalization commits included in the outgoing range, or the official gate requiring a later lifecycle/publication phase.

Reuse exact matching grants or collect missing push, draft-PR create/update, and link actions together in ONE approval request. Record each action separately, including declined/excluded operations. CLI PR creation has no assumed dry-run: show a non-executed command/action preview. For `azure-devops` fallback scripts use the actual dry-run envelope and confirmation gate. If HEAD/destination or PR body/metadata/link changes materially, renew only the affected action, not unchanged independent grants.

Step 2 of the workflow says which failed checks and findings block publication. Unrun verification is a reported gap; it does not imply passing checks. A draft PR with unrun verification is allowed only when the publication approval explicitly includes those gaps.

## Push and PR creation

1. Look for existing PRs with `scripts/find-pull-request.py --source-branch <work-branch> --status all --top 100` from the `azure-devops` directory. Its default finds only active ones. Only a result with `truncated: false` and no match proves that there is none. Verify and reuse one matching active PR; never duplicate it. Ask about several matches or a conflicting target. For an abandoned PR, ask whether the user reopens it or wants a new one. For a completed one, ask whether this is follow-up work that needs a new PR.
2. Repeat the `--before-push` check immediately before the granted push. If the output differs from the approved preview, don't push. Then run exactly this command, on first and later publications. It sends one commit to one branch, whatever the Git config says about tags, submodules or refspecs.

   ```text
   git push --no-follow-tags --recurse-submodules=check <remote> <approved-sha>:refs/heads/<branch>
   ```

   Never force. Rejection/divergence stops the action; use `git-planning` for recovery without auto-rebase/merge.
3. Run the push verification helper from the entrypoint. Push success alone is insufficient evidence that the selected destination is correct.
4. Create only the approved draft and work-item link. Pass the body as a file, as shown above. Never concatenate ticket text into shell source. Keep credentials out of previews. Do not enable auto-completion, source branch deletion, votes or work-item transitions.
5. Update an existing PR's description when it no longer describes the pushed commit. Its preview prints the present text. What differs from `pr-body-<id>.md` was added by hand, so keep it. Write the new text to `pr-body-<id>.new.md` and rename it after the update. If the old file is missing, show both texts and ask. Leave an existing matching PR's readiness state unchanged. Execute body/link updates only under their separately recorded actions from the combined publication preview; do not ask again for unchanged grants. Matching metadata/link needs no write. Never change reviewers, policies, or target as a reuse side effect.
6. Read back the PR and linked work items. Verify ID/URL, repository, source ref, recorded target ref, draft state for a newly created PR, and work-item association. If an approved link action fails after PR creation, report the existing PR and incomplete linking; do not create another PR.
7. If Azure DevOps rejects the request, nothing was written. Report its reason, correct the payload and ask for approval of the new one. A timeout or unknown create/update outcome requires a read-back lookup before retry. Partial or unavailable lookup blocks retry. Report successful push separately from failed/uncertain PR creation.

Keep the worktree and branch for review feedback. No automatic merge, PR completion, work-item closure, branch deletion, or workspace cleanup belongs to this workflow.
