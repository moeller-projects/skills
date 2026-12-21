---
name: git-worktrees
description: Set up an isolated workspace before feature work or plan execution so changes never touch the user's current checkout. Use when starting feature work that needs isolation, before executing an implementation plan, or when the user asks for a worktree. Detect existing isolation first, prefer the harness's native worktree tool, and fall back to git worktree only when no native tool exists. Do not use for branch, commit, rebase, or history planning (use git-planning), for stacked PRs (use gh-stack or git-stack), or for deciding how finished work is integrated (use branch-integration).
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Git Worktrees
  version: "2.0.0"
  summary: Establish an isolated, verified-clean workspace before starting implementation work.
---

# Git Worktrees

## Purpose

Ensure implementation happens in an isolated workspace, protecting the user's current checkout. Detect and reuse existing isolation, prefer native harness tools, and fall back to git worktree. Use `workflow-authorization` for scoped creation/setup grants and `clarify-change` only for unresolved user decisions; neither a handoff nor a repeated check requires renewed permission.

## Workflow

1. Detect existing isolation — run the checks, never assume:

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
git rev-parse --show-superproject-working-tree 2>/dev/null   # submodule guard
```

   If `GIT_DIR != GIT_COMMON` and not inside a submodule, you are already in a linked worktree — do not nest another. Verify its repository/branch matches the caller's intended workspace, preserve existing provenance, then skip to step 4. Resolve genuine conflicts through `clarify-change`, not silent adoption. A submodule checkout is a normal repo, not isolation.
2. If not isolated, reuse a matching explicit worktree-creation grant or collect the missing grant once through `workflow-authorization`. A location preference alone is not consent. Combine related known missing creation/setup permissions in one request, recording each operation separately. If creation is declined or denied, preserve the current checkout and report blocked; work in place only with explicit authorization for that target, never as a silent fallback.
3. Create the workspace, in this order of preference:
   - Native harness tool first (an `EnterWorktree`-style tool, a `/worktree` command, or a `--worktree` flag). Native tools own placement, branching, and cleanup; bypassing them creates phantom state the harness cannot see or manage.
   - Only with no native tool available, `git worktree add`. Honor an authorized explicit location; otherwise prefer an existing ignored `.worktrees/` or `worktrees/`, then a safe external location allowed by repository policy and the creation grant. For a project-local path, verify it is ignored (`git check-ignore`). Prefer a safe external/native location over modifying the original checkout; external locations need no ignore check or `.gitignore` approval. If a pinned location requires a configuration change, collect only that missing explicit grant; committing it is a separate operation.
   - Record provenance immediately: `origin: native|git-worktree`, `owner: harness|this workflow|user`, `created_at`, absolute `path`, `branch`, and `base_branch` (or `detached`). A path alone is not proof of ownership. Preserve existing provenance on reuse; never claim creation or ownership from detection alone. Pass the record unchanged to `branch-integration`; unknown, user-owned, host-managed, or missing provenance means preserve the workspace.
4. Before any implementation or setup, run `git status --short` and inspect staged, modified, and untracked paths. Distinguish the caller's known work from unrelated/user-owned changes. Preserve all user work; block overlapping edits or unsafe setup. Use `clarify-change` only when a preservation or workspace choice remains unresolved after inspection. Cleanliness is independent of test authorization.
5. Run project setup under matching explicit install/restore/build grants; reuse them without asking again at this handoff. Collect only missing operations when needed and otherwise report them as not run. Inspect indirect effects: test permission does not cover an implicit restore or build.
6. Verify a clean baseline only when test execution and its command's other operations are authorized. Otherwise report the baseline exactly as `not run — not authorized`. If an authorized baseline fails, report the failures and use `clarify-change` for whether to investigate or proceed with the known red baseline, unless that decision is already explicit.
7. Report the workspace path, branch, provenance record, and baseline result. When composed, contribute these fields to the caller's report rather than adding another exact output block.

## Output Contract

Use these fields when standalone; when composed, contribute them to the caller's report:

```text
status: ready|in-place|blocked
workspace:
  path: <absolute workspace path>
  branch: <branch name, or "detached HEAD — externally managed">
  isolation: native|git-worktree|already-isolated|none
  provenance:
    origin: native|git-worktree|unknown
    owner: harness|this workflow|user|host|unknown
    created_at: <timestamp or unknown>
    path: <same absolute path as workspace.path>
    branch: <same branch as workspace.branch>
    base_branch: <confirmed branch, detached, or unknown>
    recorded: yes|no
baseline:
  command: <test command run, or "not run — not authorized">
  result: <observed pass count/failures, or not run — not authorized>
notes:
- <consent state, status paths, or deviation, or "none">
```

`status` MUST be one of the three listed values. `in-place` requires explicit authorization to work in that checkout; declining isolation or a sandbox denial is not authorization. `ready` requires either an observed green baseline, an explicitly reported `not run — not authorized` baseline, or an explicit user decision to proceed with a disclosed red baseline. A created workspace also requires recorded provenance; missing provenance on a reused workspace prevents cleanup, not safe reuse.

## Handoffs

- Use `workflow-authorization` for permission scope/reuse and `clarify-change` for remaining user decisions, returning automatically to the authorized caller.
- Hand off branch naming, commit boundaries, and history planning to `git-planning`.
- Hand off execution of an implementation plan inside the workspace to `plan-execution`.
- Hand off integration of the finished work and workspace cleanup to `branch-integration`, including the complete provenance record.

## Error Handling

1. If creation fails with a permission or sandbox error, preserve the checkout and report blocked. Use an already-authorized alternative only if it fits the grant; otherwise collect the missing permission or resolve a real workspace choice through `clarify-change`. Never silently implement in place.
2. A red baseline follows step 6; do not silently treat it as green or repeatedly ask a settled proceed/investigate decision.
3. Unsafe location/configuration choices follow step 3. Do not manufacture an ignore-file change when a safe native/external path avoids it.

## Validation Checklist

- [ ] Isolation was detected with the git-dir checks, not assumed.
- [ ] The submodule guard ran before concluding "already in a worktree".
- [ ] An existing isolated workspace was reused, not duplicated.
- [ ] A matching explicit creation grant was reused, or only missing permission was collected; a location preference alone was not consent.
- [ ] A native harness tool was preferred over manual `git worktree add`; a safe external path avoided unnecessary ignore-file edits.
- [ ] Dependency installation/restores, builds, and baseline tests had matching grants, reused without repeated prompts, or were reported not run.
- [ ] A red baseline used an explicit proceed/investigate decision; no grant or decision was invented.
- [ ] Creation denial did not silently authorize in-place implementation, and reused provenance was not relabeled as workflow-owned.
