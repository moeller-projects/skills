---
name: git-stack
description: Run the stacked-branch workflow on Azure DevOps or any non-GitHub git server — plan layers, build a chain of branches that each build on the one below, open one reviewable PR per layer, keep the chain in sync during review, and land everything together by completing the PRs top-down so the bottom PR merges the whole feature. Use when splitting a feature into dependent, separately reviewable branches outside GitHub, or when a user mentions a stack, branch layers, or stacked or dependent PRs on Azure DevOps. Do not use for GitHub repositories with stacked PRs enabled (use gh-stack), for general Git history, branching, or recovery planning (use git-planning), or for reviewing PR content (use pr-review).
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Git Stack
  version: "4.0.0"
  summary: Stacked branches on Azure DevOps and plain git servers, reviewed layer by layer and landed together through one PR.
---

# git-stack

A stack is a chain of branches: each layer builds on the one below and gets its own PR that targets
that layer, so every PR shows a single concern. Azure DevOps has no stack support, so this workflow
uses plain git and ordinary PRs, and lands the whole stack at once. The upper PRs complete top-down
into the layers below them, and the bottom PR, the landing PR, merges the finished feature into the
trunk. Nothing has to be retargeted or rebased at the end.

```
main <- stack/billing/1-schema <- stack/billing/2-api <- stack/billing/3-ui

PR 1   stack/billing/1-schema -> main                     landing PR, completes last
PR 2   stack/billing/2-api    -> stack/billing/1-schema
PR 3   stack/billing/3-ui     -> stack/billing/2-api      completes first
```

Exact Azure DevOps commands for every step are in `references/azure-devops.md`.

## Before you start

- **Plan the layers before writing code:** compose `stack-design` for dependency order, review
  boundaries, and ownership. It is tool-neutral; this skill owns the merge-ripple and landing policy.
- **Names:** `stack/<topic>/<n>-<concern>`. The shared prefix gives stacks one CI trigger and branch
  folder; the number keeps the order visible. Repository conventions still win. Never create a
  branch named `stack/<topic>` itself: git cannot hold a branch and folder with the same name.
- **Preflight:** a clean working tree, Git 2.23+, and the trunk (the remote's default branch unless the
  user names another). Resolve the remote from the request, branch configuration, and repository
  policy; use `clarify-change` only when distinct plausible targets remain. `origin` below stands for
  the resolved remote. On Azure DevOps, use `az` with the `azure-devops` extension inside the clone;
  on other servers, the server's own PR tooling.
- **Authorization:** use `workflow-authorization` for the requested operations. Building a local
  chain does not grant pushes, PR creation/publication/description updates, reviewer changes,
  completion, branch deletion, tests/builds/restores, or repository/CI configuration changes.
  Reuse matching grants across layers; command examples are recipes, not permission.

## 1. Build the chain

```bash
git fetch origin
git switch -c stack/billing/1-schema origin/main
git add <layer files> && git commit -m "feat(billing): add invoice schema"
git switch -c stack/billing/2-api
git add <layer files> && git commit -m "feat(billing): add invoice endpoints"
git switch -c stack/billing/3-ui
git add <layer files> && git commit -m "feat(billing): add invoice screens"
git push -u origin stack/billing/1-schema stack/billing/2-api stack/billing/3-ui
```

`git switch -c` carries uncommitted changes along, so commit a layer's files before creating the next
branch.

## 2. Open one PR per layer

Each PR targets the layer below it; layer 1 targets the trunk. Create them bottom-up and keep the IDs.
After every PR ID is known, use `assets/templates/pr-description.md` to write the overview into every
description.

- Titles: `<n>/<total> <concern>`; PR 1's title also says it is the landing PR.
- Publish every PR, including PR 1. A draft cannot collect votes, so layer 1 could not be approved.
- Add reviewers to PRs 2 to n explicitly: the trunk's policies, required reviewers included, only apply
  to PRs that target the trunk.

## 3. Review and keep the chain connected

Reviewers take the PRs in any order. Every change goes on the layer that owns it, then ripples up:

```bash
git switch stack/billing/1-schema    # commit the change here, never on a higher layer
git switch stack/billing/2-api && git merge --no-edit stack/billing/1-schema
git switch stack/billing/3-ui  && git merge --no-edit stack/billing/2-api
git push origin stack/billing/1-schema stack/billing/2-api stack/billing/3-ui
```

- Merge, never rebase, in this workflow: no force pushes, no rewritten commits, and review comments
  stay where they were. The landing PR's merge type decides what the trunk's history looks like.
- Ripple after every change to a lower layer, so the PRs above it keep showing only their own layer.
- Bring in a newer trunk the same way, only when needed (conflicts, or right before landing): merge
  `origin/main` into layer 1, then ripple.
- Hand answering and applying review comments to `review-response`, naming the layer that owns each
  change.

## 4. Land everything together

Landing needs a matching explicit grant for the stack and completion/deletion scope: a completed PR
can only be reverted, not undone. Use `workflow-authorization` for any missing permission, not a new
confirmation at each layer covered by that grant. Before completing each PR, fetch its source branch
to retain the commit objects locally. After completion, record its actual source revision, not an
assumed pre-completion tip. Then, with every PR approved at its current source revision:

1. Complete PR 3 into layer 2 with a merge commit, deleting its source branch.
2. Complete PR 2 into layer 1 the same way.
3. PR 1 now holds the whole feature. Let the trunk's checks run on it, collect its approvals, and
   complete it with the trunk's usual merge type (squash gives one commit for the whole feature).

Once PR 1 shows as completed: switch to the trunk and `git pull --ff-only`. Before pruning or deleting
local branches, check each one with
`git merge-base --is-ancestor <local-layer> <completed-pr-source-sha>`, using that layer's completed PR.
Only exit 0 proves its local commits were included. If the check fails, the source revision is unknown,
or its commit object is unavailable, preserve the branch and report why. Do not compare against trunk
ancestry: a squash merge replaces the source commit IDs. Within the user's matching cleanup grant,
delete only verified branches using `git branch -D <verified-layer>`, then `git fetch --prune`.

## Guardrails

- Complete strictly from the top: n, then n-1, down to 1. A lower PR completed first leaves the PR above
  it targeting a merged branch; see `references/recovery.md`.
- Never set auto-complete on a stack PR before landing. A layer branch has no policies, so the PR
  completes as soon as it can merge; on PR 1, auto-complete lands a partial feature.
- Never put branch policies on `stack/` branches. Any policy makes Azure DevOps require a PR for every
  change and refuse to delete the branch, which breaks the ripple and the cleanup. Build the layers with
  a CI trigger instead (`references/azure-devops.md`).
- Rewriting a pushed layer (rebase, amend, reset) follows `git-planning`'s history-safety discipline:
  preserve rescue refs, require the matching rewrite grant, and use `--force-with-lease` only.

## Report

Maintain one current stack record with `assets/templates/stack-status.md` in the caller's existing
artifact or an authorized report: every layer's branch, PR, target, review/check state, containment
evidence, and real next action. Use `concise-output` for meaningful progress deltas and final human
delivery, not a full unchanged stack table after every step. Preserve unknown evidence and landing
blockers; formatting an update does not authorize another containment/check command.

## More detail

- `assets/templates/pr-description.md` — read when drafting or updating each layer's stack overview.
- `assets/templates/stack-status.md` — read when reporting progress, blockers, or landing status.
- `references/azure-devops.md` — read for the exact `az` commands per step, PR IDs, votes and checks,
  completion options, the CI trigger, auto-complete, and retargeting.
- `references/recovery.md` — read when a ripple conflicts, a PR completed out of order, the landing PR
  conflicts with the trunk, a layer must be split, reordered, or dropped, or a landing must be undone.
- `references/variants.md` — read when the parts are independent (integration branch), the trunk
  allows only linear history, one layer must ship early, or the server is not Azure DevOps.
- `tests/validation-checklist.md` — consult before landing and before reporting the workflow complete.

## Handoffs

- Use `stack-design` for neutral layer design; no GitHub tooling is needed for that discipline.
- Use `workflow-authorization` for operation scope and missing permissions.
- Use `clarify-change` for material user choices left after inspection, then resume this stack.
- Follow `git-planning` for history-safety discipline before rewriting pushed layers.
- Hand off GitHub repositories with stacked PRs enabled to `gh-stack`.
- Hand off Git history, recovery, and commit planning outside this workflow to `git-planning`.
- Hand off reviewing PR content to `pr-review`, and answering review comments to `review-response`.
- Hand off work items and other Azure DevOps operations to `azure-devops`.
- Hand off isolated workspace setup to `git-worktrees`.

## Error Handling

- If the working tree is dirty, or a merge or rebase is in progress, stop and report it before
  switching branches.
- If a push is rejected because a layer moved on the remote, first fetch the selected remote
  (`git fetch origin` in these examples). Then, on the owning layer, merge the refreshed
  `origin/<layer>`, ripple, and push again. Never force-push past the rejection.
- If a PR lacks approvals, a check fails, a PR reports conflicts, or the completion order is unclear,
  stop landing and report the blocker.
