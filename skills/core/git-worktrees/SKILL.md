---
name: git-worktrees
description: "Use when creating or reusing an isolated Git worktree before implementation. For history planning use git-planning."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Git Worktrees
  version: "3.2.0"
  summary: Establish an isolated, verified-clean workspace before starting implementation work.
---

# Git Worktrees

## Purpose

Ensure implementation happens in an isolated workspace, protecting the user's current checkout. Detect and reuse existing isolation, prefer native harness tools, and fall back to git worktree.

## Workflow

1. Detect existing isolation — run the checks, never assume:

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
git rev-parse --show-superproject-working-tree 2>/dev/null   # submodule guard
```

   If `GIT_DIR != GIT_COMMON` and not inside a submodule, you are already in a linked worktree — do not nest another. Verify its repository/branch matches the caller's intended workspace, preserve existing provenance, then skip to step 4. Resolve conflicts before adopting it. A submodule checkout is a normal repo, not isolation.
2. Only when isolation is missing, read `rules/creation.md`. Require explicit permission to create the worktree. Prefer native tooling if it can create the requested branch from the requested base. Preserve the checkout on denial and obtain explicit direction before working in place.
3. Verify the created workspace. Immediately record the provenance fields below. Preserve original ownership and provenance on reuse.
4. Before any implementation or setup, run `git status --short` and inspect staged, modified, and untracked paths. Distinguish the caller's known work from unrelated/user-owned changes. Preserve all user work; block overlapping edits or unsafe setup.
5. For implementation, inspect and follow existing project setup instructions. Check for networked or destructive hooks. For planning alone record setup and baseline as outside scope.
6. Run the local baseline before implementation. Record pre-existing failures. For a red baseline, resolve whether to investigate or proceed with the disclosed failure. Reuse any explicit decision.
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
  command: <test command run, or "not run — <reason>">
  result: <observed pass count/failures, or not run — <reason>>
notes:
- <consent state, status paths, or deviation, or "none">
```

`status` MUST be one of the three listed values. `in-place` requires explicit authorization to work in that checkout; declining isolation or a sandbox denial is not authorization. `ready` requires either an observed green baseline, an explicitly reported `not run — <reason>` baseline, or an explicit user decision to proceed with a disclosed red baseline. A created workspace also requires recorded provenance; missing provenance on a reused workspace prevents cleanup, not safe reuse.

## Handoffs

- Hand off branch naming, commit boundaries, and history planning to `git-planning`.
- Hand off execution of an implementation plan inside the workspace to `plan-execution`.
- Hand off integration of the finished work and workspace cleanup to `branch-integration`, including the complete provenance record.

## Error Handling

1. On a permission or sandbox error, preserve the checkout and report the blocked step.
2. A red baseline follows step 6; do not silently treat it as green or repeatedly ask a settled proceed/investigate decision.
3. If ownership is missing or uncertain, preserve the worktree. A path alone never authorizes cleanup.
