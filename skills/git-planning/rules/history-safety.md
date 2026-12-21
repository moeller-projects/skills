# Rule: History Safety

> Impact: critical

## Description

Plan destructive history rewrites with a specific execution grant, blast-radius disclosure, and a recoverable reference; `workflow-authorization` owns grant assessment.

## Apply When

- Rewriting commits, moving branch tips, or undoing published history.

## Checks

- Never plan force-pushes to shared branches; prefer `git revert` for published history.
- Plan a rescue branch or captured tip/reflog reference before destructive work.
- Every destructive operation names affected users/refs, its matching grant or missing execution permission, and an exact recovery command. Drafting the plan does not require that execution grant.
- Abort commands are provided for interrupted merge or rebase states.

## Anti-Pattern

Running `git reset --hard`, `git rebase`, or `git push --force` on an unknown or shared branch with no recovery point.
