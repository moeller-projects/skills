# Creating an isolated workspace

Check the intended repository, branch, base and location first. A matching existing worktree needs no creation. A location preference alone does not grant permission to create a worktree.

1. Reuse an explicit request for this creation and target. Otherwise show the proposed native action or exact Git command and ask once. Combine any known missing setup or configuration approvals and record their answers independently.
2. Use the harness's native worktree operation only if it can create this branch from this base. Let it manage placement and lifecycle. Some can't. Claude Code's `EnterWorktree`, for example, takes a name but no base. In that case use `git worktree add` and then enter the new path with the native operation, if it supports that.
3. For Git, pass `--no-track` when the new branch starts from a remote branch, as in `git worktree add --no-track -b <branch> <path> origin/dev`. Git otherwise makes the base its upstream. If a native tool set that upstream, run `git branch --unset-upstream <branch>` on the new branch. Honor an explicit destination. Otherwise prefer an existing ignored `.worktrees/` or `worktrees/` directory. For project-local paths verify the actual path with `git check-ignore`. Choose a safe external path when possible. Obtain separate approval for a necessary configuration or ignore-file change.
4. Verify the resulting path, branch and base. Record ownership, creation time and origin immediately. Keep user-owned or host-managed worktrees intact. If creation is declined, denied or interrupted, inspect partial state and preserve the original checkout. Never delete or recreate an ambiguous target.

A request for a local implementation includes existing local checks in the selected workspace. Planning alone does not start implementation setup. Inspect indirect effects before following setup instructions, especially live-service hooks and new dependencies.
