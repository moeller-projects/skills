# Edge-Case Example — Published Branch

## Scenario

A shared `main` branch contains a bad commit and another team is working from it.

## Expected Decision

Because other teams use this branch, preserve shared history: create a new commit with `git revert <bad-commit>`, review the revert diff, and push normally. If the bad commit includes secrets, stop and hand off to the security or incident process rather than relying on Git history cleanup alone.

## Rescue Reference Lifecycle

Plan a rescue reference before a local rewrite; the caller executes only with matching authority:

```bash
original_tip=$(git rev-parse --verify HEAD) && git branch rescue/parser-before-rewrite "$original_tip"
git reflog show parser
```

After checking the rewritten result, compare the original tip with the rescue branch and inspect `git range-diff` for dropped changes. Retain the branch if anything is uncertain. A rewrite can leave the old tip unmerged. For approved cleanup, first confirm the branch is workflow-owned and absent from every worktree, then delete only if the ref still names the recorded original tip.

```bash
git worktree list --porcelain
git update-ref -d refs/heads/rescue/parser-before-rewrite "${original_tip:?missing recorded SHA}"
```

Capture and verify the full `original_tip` SHA before the rewrite. Never run cleanup with an empty value. Recover a private branch from the rescue ref before cleanup if necessary. Use `git revert` for published history.
