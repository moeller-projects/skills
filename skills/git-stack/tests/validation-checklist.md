# Git Stack — Validation Checklist

## Trigger Check

- [ ] The remote is Azure DevOps or another non-GitHub server; GitHub repositories with stacked PRs enabled went to `gh-stack`.
- [ ] The work splits into dependent layers that each deserve their own review.

## Build Check

- [ ] `stack-design` supplied neutral layer boundaries before code, with no `gh-stack` dependency.
- [ ] Layers have one concern each, named `stack/<topic>/<n>-<concern>` or the repository's convention.
- [ ] No branch is named `stack/<topic>` itself.
- [ ] Each layer was branched from the one below, and layer 1 from the remote trunk.
- [ ] The remote was resolved from evidence; only genuinely ambiguous targets needed `clarify-change`.
- [ ] Each side effect has a matching grant; implementation alone did not authorize publishing, landing, cleanup, or execution.

## PR Check

- [ ] Each PR targets the layer below; PR 1 targets the trunk and is marked as the landing PR.
- [ ] Every PR is published and carries the stack overview; PRs 2 to n have reviewers added explicitly.
- [ ] No stack PR has auto-complete set, and no branch policy exists on `stack/` branches.

## Review Check

- [ ] One complete stack record stays current; human updates report meaningful changes or blockers without repeating unchanged rows after every step.
- [ ] Every change was committed on the owning layer and rippled upward with merges, or followed the linear-history variant in `references/variants.md`.
- [ ] No pushed layer was rewritten without `git-planning`'s history-safety steps.
- [ ] Linear-history ripples preserved rescue refs and verified the resulting chain before pushing.
- [ ] Rejected pushes were handled using refreshed remote-tracking refs.

## Landing Check

- [ ] A matching landing/completion/deletion grant covers the actual stack; covered layers did not cause repeated permission questions.
- [ ] PRs were completed top-down with merge commits (or the linear-history variant), and PR 1 last with the trunk's merge type.
- [ ] Each completion was confirmed as `completed` before advancing to the next PR.
- [ ] PR 1's checks and approvals passed on the whole feature.
- [ ] Remote source branches were removed; local branches were deleted only after `SKILL.md`'s cleanup checks and approval, or preserved with the reason reported.

## Error Format

```text
error: <what went wrong>
blocked: <the layer or PR, and the state that blocks it>
recovery: <exact command, or the section of references/recovery.md>
```
