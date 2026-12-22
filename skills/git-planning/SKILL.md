---
name: git-planning
description: "Use when planning Git branches, splitting commits, rewriting history or recovering from a rebase. Direct commit requests stay with the caller."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Git Planning
  version: "3.1.0"
  summary: Plan safe, disciplined Git history, branching, commit, rebase, recovery, and stacked PR operations.
---

# Git Planning

## Purpose

PLAN-ONLY: produce a safety-first command plan for Git history, branches, commits, rebases, merges, conflict recovery, and dependent PRs. Use supplied state or authorized read-only inspection; never execute the plan's mutation, publication, verification, or cleanup commands. For a request to commit now, return the staged scope and subject to the active caller, which performs the requested commit and verifies its SHA. Do not stop at a plan.

## Workflow

1. Inspect status, staged changes, remote refs, publication and consumers. Establish ownership before assuming a branch is private.
2. Choose atomic commits and an integration strategy. For stacks, record parents, order, conflict handling and retargeting.
3. Identify unrelated files, secrets, generated debris and accidental history changes. Include verification checkpoints.
4. Order exact commands by dependency. Label each `safe`, `cautious` or `destructive` and explain why. Include affected refs, people and exact recovery commands for destructive steps.
5. Before returning a plan, pipe the complete plain-text contract to `python scripts/validate-output.py`. Fix errors and rerun. If unavailable, state the gap. Assess actual risks separately.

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

- Hand off PR content review to `pr-review`.
- Hand off CI/CD, deployment, rollout, or pipeline configuration to `operations`.
- Hand off live production stabilization to `incident-response`.
- For stack execution, recommend `gh-stack` on GitHub with stacked PR support enabled, or `git-stack` on Azure DevOps, plain Git or GitHub without that support.
- Hand off isolated-workspace setup before implementation to `git-worktrees`.
- Hand off integration of finished, verified work to `branch-integration`.
- When integrating a worktree, pass the complete recorded provenance from `git-worktrees`; a path alone never authorizes cleanup.

## Error Handling

When publication or ownership is uncertain, investigate the refs and identify any blocked operations. For recovery, specify where to stop and how to undo each risky step.

## Resources

- `assets/templates/output.md` — use for every Git operation plan.
- `assets/examples/happy-path.md` — use as a complete private-branch rebase and stacked-PR example.
- `assets/examples/edge-case.md` — use when undoing a published/shared change safely.
- `tests/validation-checklist.md` — consult when reviewing contract and safety requirements.

## References

- Read `references/workflow.md` when ordering a multi-step recovery or branch operation.
- Read `references/examples.md` when an equivalent commit, rebase, merge, undo, or stacked-PR example is needed.

## Rules

- `rules/branch-strategy.md` — read when choosing a branch, base or integration strategy.
- `rules/commit-hygiene.md` — read when splitting, staging or amending commits.
- Read `rules/history-safety.md` before planning a rewrite, destructive operation or published undo.
- Read `rules/recovery-and-stacks.md` when resolving conflicts, recovering commits, or updating stacks.

## Tests

- Run `tests/run-validation.py` when changing the output contract or validator.
