---
name: git-planning
description: Plan safe Git branch, commit, merge, rebase, conflict-recovery, and undo operations with exact commands and rollback paths. Use when choosing history strategy, atomic commit boundaries, Conventional Commit messages, or recovery steps. PLAN-ONLY; do not execute the plan. Do not use for PR content review, deployment, live incidents, or running stacked-branch workflows; use pr-review, operations, incident-response, gh-stack, or git-stack.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Git Planning
  version: "2.1.0"
  summary: Plan safe, disciplined Git history, branching, commit, rebase, recovery, and stacked PR operations.
---

# Git Planning

## Purpose

PLAN-ONLY: produce a safety-first command plan for Git history, branches, commits, rebases, merges, conflict recovery, and dependent PRs. Use supplied state or authorized read-only inspection; never execute the plan's mutation, publication, verification, or cleanup commands. Execution belongs to the caller, even when permission already exists.

## Workflow

1. Inspect repository state, branch publication status, remotes, and collaboration constraints; do not assume a branch is private.
2. Define the logical change and branch/stack topology, then choose atomic commit boundaries and a Conventional Commit message.
3. Select rebase or merge using shared-history and collaboration criteria; document conflict-resolution order for dependent branches.
4. Build ordered operations with exact commands, a risk tier (`safe`, `cautious`, or `destructive`), rationale, and verification checkpoints.
5. Apply the history-safety and recovery rules to every proposed rewrite, conflict recovery, or stack update.
6. Inspect available diffs for unrelated files, secrets, generated debris, and accidental history changes; plan any remaining pre-publication checks rather than claiming they ran.

## Output Contract

Return a plan using `assets/templates/output.md` with:

- `context`, `branch_strategy`, and `commit_plan`.
- An ordered `operations` list where every item has an exact command, rationale, and risk tier.
- `safety_notes` covering destructive commands and shared-branch constraints.
- `rollback` with a recovery path and exact commands.
- Conventional Commit format: `type(scope): imperative description`; breaking changes use a `BREAKING CHANGE:` footer.
- Never force-push a shared branch; prefer `git revert` over reset for published history.

Every commit item MUST include its own message and breaking footer. Every operation MUST use the next `O-NN` identifier in order and include all required fields. Record execution permission in `confirmation` as `not_required`, `REQUIRED: <missing grant>`, or `GRANTED: <matching grant and source>`. This records authority, not a request to approve drafting the plan. The validator checks item structure and destructive safeguards; it cannot grant permission or prove commands ran.

## Handoffs

- Use `workflow-authorization` to assess the caller's execution permissions without asking again for matching grants. Mark missing grants in the plan; this skill still does not execute it.
- Use `clarify-change` for material ownership, target, or collaboration choices unresolved after inspection, then resume planning.
- Hand off PR content review to `pr-review`.
- Hand off CI/CD, deployment, rollout, or pipeline configuration to `operations`.
- Hand off live production stabilization to `incident-response`.
- Use `skill-routing` with capability `stack.manage` and verified forge context to select an available stack workflow. Return that handoff to the caller; selecting it does not execute this Git plan.
- Hand off isolated-workspace setup before implementation to `git-worktrees`.
- Hand off integration of finished, verified work to `branch-integration`.
- When integrating a worktree, pass the complete recorded provenance from `git-worktrees`; a path alone never authorizes cleanup.

## Error Handling

- If publication or ownership is unknown, investigate available facts, then mark dependent operations blocked with the missing evidence or human decision. Do not invent private-branch status.
- For conflict or recovery handling, follow `rules/history-safety.md` and `rules/recovery-and-stacks.md`.
- If scope includes PR review, deployment, or incident response, produce only the Git portion and name the handoff.

## Validation Checklist

- [ ] Every operation has an exact command, rationale, and risk tier.
- [ ] Commits are atomic and use valid imperative Conventional Commit subjects, with a footer on each item.
- [ ] Branch naming and stack dependencies are explicit.
- [ ] Rebase-versus-merge choice cites whether history is shared or published.
- [ ] Diff hygiene checks cover unrelated changes, secrets, generated debris, and staged contents.
- [ ] Every destructive operation records its matching grant or missing execution permission, blast radius, and exact rollback/recovery command; no permission is needed merely to draft it.
- [ ] Published history is reverted rather than reset; shared branches are never force-pushed.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — use for every Git operation plan.
- `assets/examples/happy-path.md` — use as a complete private-branch rebase and stacked-PR example.
- `assets/examples/edge-case.md` — use when undoing a published/shared change safely.
- `scripts/validate-output.py` — use as ordinary static lint of a draft plan; it neither runs nor authorizes the plan's commands.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to exercise valid and invalid fixtures.
- `tests/validation-checklist.md` — consult when reviewing contract and safety requirements.

## References

- Read `references/workflow.md` when choosing a branch operation or recovery path.
- Read `references/examples.md` when an equivalent commit, rebase, merge, undo, or stacked-PR example is needed.

## Rules

- Read `rules/commit-hygiene.md` when checking commit contents or message hygiene.
- Read `rules/history-safety.md` before rewriting published/shared history.
- Read `rules/branch-strategy.md` when selecting branch topology.
- Read `rules/recovery-and-stacks.md` when resolving conflicts, recovering commits, or updating stacks.
