# Variants

## Contents

- [Independent parts: integration branch](#independent-parts-integration-branch)
- [Linear history](#linear-history)
- [Ship one layer early](#ship-one-layer-early)
- [Other servers](#other-servers)

## Independent parts: integration branch

When the parts do not depend on each other, fan out instead of chaining:

```
main <- feature/billing <- feature/billing-schema
                        <- feature/billing-api
                        <- feature/billing-ui
```

- Create `feature/billing` from the trunk and push it; branch every part from it.
- Each part's PR targets `feature/billing`. Complete them in any order, with merge commits.
- Once every part is in, one PR from `feature/billing` into the trunk lands everything under the
  trunk's checks. It is the landing PR, and the guardrails in `SKILL.md` apply to it.
- Name the parts `feature/billing-<part>`, never `feature/billing/<part>`.
- Keep the integration branch current by merging the trunk into it, then into the open parts.
- A part that depends on another part stacks on it, and that small chain lands top-down into the
  integration branch.

## Linear history

When the trunk allows only rebase or semi-linear merges, keep merge commits out of the stack:

- Every ripple rewrites pushed branches, so apply `git-planning`'s history-safety discipline before
  changing anything. Record every layer's old tip and preserve its rescue branch before changing
  the lower layer. These commands require Git 2.38+.
- Rebase affected layers individually, bottom-up, instead of merging. Locate branch owners with
  `git worktree list --porcelain`; run each rebase in the clean worktree already holding that layer,
  or the current clean worktree if the branch is not checked out elsewhere:

  ```bash
  git rebase --no-update-refs --onto <new-parent-tip> <old-parent-tip> <layer>
  ```

  For the example stack, rebase layer 2 from the saved old layer-1 tip onto its new tip, then rebase
  layer 3 from the saved old layer-2 tip onto its new tip. Stop on any failure; resolve or abort before
  continuing. `--no-update-refs` overrides `rebase.updateRefs`, keeping rescue and unrelated branch
  refs unchanged. Bulk `--update-refs` would move those refs and skip layers checked out elsewhere.
- Before pushing, verify rescue refs still match their recorded tips and check that each lower layer
  is an ancestor of the layer above with `git merge-base --is-ancestor <lower-layer> <upper-layer>`.
  Push only after every check succeeds, using the authorized `--force-with-lease` operation:

  ```bash
  git push --force-with-lease origin stack/billing/2-api stack/billing/3-ui
  ```

  Azure Repos gives a branch's creator force push on it automatically; anyone else needs that
  permission granted.
- Complete PRs n to 2 with **Rebase and fast-forward** on their web pages, because the CLI only switches
  squash on or off. Each layer already contains its target, so each completion is a fast-forward.
  Complete PR 1 with the trunk's merge type.

## Ship one layer early

When layer 1 must reach the trunk before the rest is ready, use `clarify-change` if that delivery
choice is unsettled, then `SKILL.md`'s authorization boundary for the changed landing scope. PR 2
becomes the landing PR: retarget it to the trunk, merge `origin/main` into layer 2, ripple, and update
the overview in every description (`recovery.md`).

## Other servers

The workflow needs only git and PRs whose target branch you choose. On GitHub without stacked PRs,
GitLab, Gitea, Forgejo, or Bitbucket, open the same source and target pairs with the server's own
tooling. The guardrails apply unchanged; the policy and auto-complete details in `azure-devops.md` are
specific to Azure DevOps. GitHub repositories with stacked PRs enabled go to `gh-stack`.
