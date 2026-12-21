# Branch and publication safety

## Tool selection

Read installed `skill://azure-devops-cli` and its repos/PR reference before using Azure CLI operations. Availability of a skill is not proof that `az`, the Azure DevOps extension, or authentication works. Check read-only availability and identity first, with automatic extension installation disabled. Do not install extensions, log in interactively, persist CLI defaults, or expose credentials without explicit permission. Supply organization, project, repository, source, and target explicitly rather than relying on mutable defaults or automatic Git detection.

Use `azure-devops` for the normalized handoff consumed by `spec-writing`; do not manufacture its producer envelope from ad-hoc CLI output. Prefer the CLI for supplementary ADO reads and approved draft-PR/link operations. Keep local branch creation, commits, and pushes in Git.

If CLI skill/runtime/authentication is unavailable, use the guarded `azure-devops` write scripts only for capabilities they actually expose. Inspect the installed PR-creation script's documented flags: the current repository version has no draft flag or work-item-link option. Never silently create a ready PR in place of a draft, invent a flag, or create a ready PR then convert it. Finish reachable local work and report draft publication blocked if no supported approved path exists. Do not silently switch authenticated identities or install tools to bypass a blocker.

`humanizer` is an optional installed prose skill, not a bundled dependency. Read it before use; use embedded mode for PR text and file mode for docs. Preserve IDs, refs, SHAs, code, commands, links, evidence, requirements, and MUST/SHALL strength. Apply it before approvals; a semantic edit afterward requires renewed approval. Report unavailable optional skills without claiming they ran.

## Resolve the base and work branch

1. Inspect current branch, worktrees, dirty/staged/untracked paths, remotes, upstream, and relevant existing PRs. Follow `git-planning` and `git-worktrees`; do not infer isolation from a directory name. Never move, stage, or stash user changes to make the workflow fit.
2. Follow `azure-devops`'s canonical read-identity policy for supplied identifiers and checkout remotes; resolve and cross-check read targets without a routine confirmation prompt. Verify fetch and push repository identity separately, including fork source repositories and name/ID aliases. Same branch names are not identity evidence; automatic read resolution does not authorize a push or other mutation.
3. For a new branch, use explicit `base_branch` or `origin/dev`. Verify it exists and is a branch ref in the intended repository. Fetch the selected remote branch before recording its start SHA; fetching is not restore/build/test. Do not reset, pull into, or switch the user's base branch. A missing default is a blocker, not permission to choose `main` or the current branch.
4. For a resumed branch, use explicit base input, otherwise workflow provenance, otherwise its verified PR target. If those conflict or none exists after inspection, use `clarify-change` for the base decision. Git does not store the creation parent branch; upstream usually names the feature branch's push destination, not its base. Never derive the base from upstream/naming alone or reset an existing branch to a newly supplied base.
5. Normalize a remote-tracking base such as `origin/dev` into local ref `refs/remotes/origin/dev` and PR target `refs/heads/dev` in the confirmed base repository. A local base such as `dev` needs an established remote branch/repository mapping. Refuse ambiguous, non-branch, or unpushable targets. Record the repository, base ref, start SHA, and PR target once; do not recompute the target from whichever branch is checked out later. Different source/target repositories require an explicitly verified supported fork PR path; never approximate one with same-repository commands.
6. Prefer repository naming; otherwise use `feat/<id>-<slug>` or `fix/<id>-<slug>` for a bug. Validate the ref. Verify a matching branch/worktree's work-item/PR association and authority before reuse; a slug alone does not prove ownership. Reuse an established matching workspace without another selection ritual. Use `clarify-change` for conflicting association or an unresolved reuse/stop choice. Never overwrite, auto-suffix duplicates, or adopt another item's branch.
7. Use `git-worktrees` to reuse isolation and applicable creation/setup grants; collect only missing operations through `workflow-authorization`. Record complete provenance. New work branches must not track the base as push upstream; establish the feature upstream only at approved first push. Preserve the original checkout and existing worktrees.

## Small commits

Use `git-planning` to choose atomic boundaries. A slice may need multiple independently reviewable commits; keep a behavior change with its required tests/docs rather than splitting it into broken intermediate commits. Do not chase a line-count quota.

Use Conventional Commit subjects with lowercase imperative descriptions, for example:

```text
fix(checkout): reject expired delivery slots

Refs: AB#12345
```

Use breaking-change notation/footer when applicable. Record each task's full SHA/range in the ledger. Inspect staged contents; stage only owned paths or hunks, never blanket-stage a dirty workspace. Do not amend user commits, rewrite published history, or squash a completed series without explicit direction. Review corrections become additional focused commits. There must be no unpublished fix hiding in the working tree at publication.

## Publication action plan

Before the single publication approval, automatically verify current source/target identity, remote state, and lifecycle phase. Show:

- Work item, verified source repository, explicit push remote/destination branch, and current local HEAD SHA.
- Outgoing commits and whole-branch diff against the recorded PR target, including any commits not produced by this workflow. Unrelated commits must be resolved before publication; never silently publish them.
- Base repository and actual target branch, draft state, PR title/body, and work-item-link action.
- Tests, restore, and build actually run, known failures, unrun verification, and review verdicts.
- Requirement/criterion fulfillment, current source freshness, and owner-acknowledgment evidence from `work-item-alignment`, alongside generic proof from `verification-before-completion`.
- Finalization commits included in the outgoing range, or the official gate requiring a later lifecycle/publication phase.

Use `workflow-authorization` to reuse exact matching grants or collect missing push, draft-PR create/update, and link actions together in ONE approval request. Record each action separately, including declined/excluded operations. CLI PR creation has no assumed dry-run: show a non-executed command/action preview. For `azure-devops` fallback scripts use the actual dry-run envelope and confirmation gate. Prose approval alone is not write permission. If HEAD/destination or PR body/metadata/link changes materially, renew only the affected action, not unchanged independent grants.

Never silently publish with observed failing checks or unresolved critical/important review findings. Unauthorized verification is a reported gap; it does not imply passing checks. A draft PR with unrun verification is allowed only when the publication approval explicitly includes those gaps. Do not broaden authorized narrow tests into a full suite.

## Push and PR creation

1. Query existing PRs for the exact source repository/branch and target with complete pagination. Empty/incomplete results do not prove absence. Verify and reuse one matching active PR; never duplicate it. Use `clarify-change` for unresolved multiple matches, conflicting targets, or completed/abandoned-PR branch reuse; a decision does not itself authorize reopening/writing.
2. Recheck HEAD and remote branch immediately before the granted push. On first publication, push the named work branch to the explicit verified remote and establish its upstream. Later pushes still name that destination explicitly. Never force. Rejection/divergence stops the action; use `git-planning` for recovery without auto-rebase/merge.
3. Verify the remote branch tip equals the approved HEAD. Push success alone is insufficient evidence that the selected destination is correct.
4. For a new same-repository PR, the CLI operation has this shape after resolving all values and approving the title/body:

```text
az repos pr create --organization <org-url> --project <project> --repository <repo-id> --source-branch <work-branch> --target-branch <base-branch-without-remote> --title <approved-title> --description <approved-body> --draft true --work-items <work-item-id> --detect false --output json
```

Pass each value via an argument API, not by concatenating work-item-derived text into shell source. For multiline/long Windows text, follow the installed CLI skill's long-comment guidance and supported file-input path; never invent an `@file` convention. Do not expose secrets through command previews. Do not enable auto-complete, automatic source deletion, votes, or work-item transitions.

5. Leave an existing matching PR's readiness state unchanged. Execute body/link updates only under their separately recorded actions from the combined publication preview; do not ask again for unchanged grants. Matching metadata/link needs no write. Never change reviewers, policies, or target as a reuse side effect.
6. Read back the PR and linked work items. Verify ID/URL, repository, source ref, recorded target ref, draft state for a newly created PR, and work-item association. If an approved link action fails after PR creation, report the existing PR and incomplete linking; do not create another PR.
7. A timeout or unknown create/update outcome requires a read-back lookup before retry. Partial or unavailable lookup blocks retry. Report successful push separately from failed/uncertain PR creation.

Keep the worktree and branch for review feedback. No automatic merge, PR completion, work-item closure, branch deletion, or workspace cleanup belongs to this workflow.
