# Recovery

## Contents

- [A ripple merge conflicts](#a-ripple-merge-conflicts)
- [A PR completed out of order](#a-pr-completed-out-of-order)
- [The landing PR conflicts with the trunk](#the-landing-pr-conflicts-with-the-trunk)
- [A layer changes after the layers above were approved](#a-layer-changes-after-the-layers-above-were-approved)
- [Split, reorder, or drop a layer](#split-reorder-or-drop-a-layer)
- [A pushed layer was rewritten](#a-pushed-layer-was-rewritten)
- [Undo a landing](#undo-a-landing)

## A ripple merge conflicts

The upper layer's code meets the changed lower layer. Resolve it in the upper layer, with that layer's
intent:

```bash
git status                                # lists the conflicted files
# edit them, then:
git add <files> && git merge --continue
git merge --abort                         # or back out, and ask
```

Then continue the ripple from that layer upward and push. Tell the reviewers of that layer's PR what
the resolution changed.

## A PR completed out of order

A lower PR completed while a PR above it was still open. The PR above now targets a merged branch, which
may also be deleted, and Azure DevOps does not retarget it.

- **PR k completed early into layer k-1** (for example PR 2 before PR 3): retarget PR k+1 to layer
  k-1 (`azure-devops.md#retarget-a-pr`), merge `origin/<layer k-1>` into layer k+1, push, and
  continue top-down.
- **PR 1 completed early:** layer 1 is in the trunk on its own, and PR 2 becomes the landing PR.
  Retarget it to the trunk, merge `origin/main` into layer 2, ripple, update the overview in every
  description, and continue top-down.

## The landing PR conflicts with the trunk

`mergeStatus` is `conflicts` on PR 1. Resolve it once, preferably after PRs 2 to n have landed in
layer 1:

```bash
git fetch origin
git switch stack/billing/1-schema && git merge --ff-only origin/stack/billing/1-schema
git merge origin/main                     # resolve, git add, git merge --continue
git push origin stack/billing/1-schema
```

Before the upper PRs have landed, ripple the merge up as usual.

## A layer changes after the layers above were approved

Commit on the owning layer, ripple, and push. The upper PRs keep their diffs, because the ripple only
brings in what their targets already contain. Their approvals stay too, because stack branches have no
policies that reset votes. Tell the owning layer's reviewers what changed.

## Split, reorder, or drop a layer

These change the chain itself: use `stack-design` for the intended boundaries and `git-planning`
for safe history changes before touching branches. Bring the affected layers, their PRs, and which
PRs to retarget or abandon; apply `SKILL.md`'s authorization boundary to those writes. Typical outcomes:

- **Insert** a layer between k and k+1: branch it from layer k and name it `<k>a-<concern>` instead
  of renumbering, because a PR's source branch cannot be renamed. Commit, merge it into layer k+1,
  ripple, open its PR into layer k, and retarget PR k+1 to it.
- **Drop** a layer: possible only when nothing above depends on it. Abandon its PR, `git revert` its
  commits on the layer above, and retarget that layer's PR one level down.
- **Reorder:** usually cheaper to drop and re-add than to move commits between published branches.

## A pushed layer was rewritten

Someone amended, rebased, or reset a layer that was already pushed, so local and remote disagree.
Inspect which side has what; honor a settled resolution or use `clarify-change` if ownership/intent
remains genuinely ambiguous:

```bash
git fetch origin
git log --oneline origin/<layer>..<layer>     # only local
git log --oneline <layer>..origin/<layer>     # only remote
```

Keeping the remote and replaying local work on top of it, or force-pushing the local version, are both
history rewrites. Follow `git-planning`'s history-safety discipline: rescue branch
(`git branch rescue/<layer> <layer>`), matching rewrite authorization, and `git push --force-with-lease` only.

## Undo a landing

Never reset the trunk. Open the completed landing PR and select **Revert**: Azure DevOps creates a
branch with one commit that undoes the whole PR, plus a PR that merges it. The layer PRs stay completed;
redo the work as a new stack.
