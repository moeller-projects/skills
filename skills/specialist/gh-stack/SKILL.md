---
name: gh-stack
description: "Use when managing stacked pull requests on GitHub with gh stack enabled. Otherwise use git-stack."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: GH Stack
  version: "4.0.0"
  summary: Create, maintain, and merge stacked pull requests with the gh stack CLI extension.
---

# gh-stack

`gh stack` manages an ordered chain of dependent branches and pull requests. Each branch has one PR
based on the branch below it, so reviewers see only that layer's diff. Use `gh stack view --json` to
inspect the chain. Compose `stack-design` before creating layers or changing their ownership.

Account for compound effects:
`init` enables rerere, `sync` rebases and pushes, `submit` pushes and creates/updates PRs, and
`--prune` deletes local branches. Command examples and non-interactive flags are not grants.

If no working agreement is loaded, show the planned external writes once and ask. The approval covers the same workflow on the same target for this session, including new commits and text. Ask again for another target, a new kind of action or anything destructive.
`merge`, `unstack`, `--prune` and `--accept-base-change` always need their own approval.

## Setup

Requires Git 2.36+ and an authenticated GitHub CLI 2.90.0+.

This skill describes gh-stack **v0.3.0**, compared with its source, release notes and the
[command reference](https://docs.github.com/en/pull-requests/reference/stacked-prs-cli-commands).
Check `gh extension list`. Before v0.3.0, `push` and `submit` weren't atomic, and the flags
`--no-atomic` and `--accept-base-change` didn't exist. If the version differs, trust
`gh stack <command> --help`, and ask before you upgrade the extension.

```bash
gh extension install github/gh-stack
git config rerere.enabled true         # remember conflict resolutions
git config --get remote.pushDefault    # inspect; do not overwrite existing policy
git remote -v                          # identify the intended push remote
```

If `remote.pushDefault` is unset, resolve the intended remote from the request and repository policy;
ask the user only if distinct plausible targets remain. Verify it exists with
`git remote get-url <name>`, then pass `--remote <name>` wherever supported. Do not choose `origin`
by convention alone or overwrite existing configuration.
For `checkout` or `trunk` in a multiple-remote repository, an unset `remote.pushDefault` is a blocker
because those commands lack `--remote`. Review the specific local config
change before `git config --local remote.pushDefault <resolved-name>`; an existing matching grant
suffices. Otherwise leave configuration unchanged and block only the dependent command.

## Non-interactive use

`gh stack` branches on whether **stdout is a TTY**. Piped, most commands error cleanly or print
static text; under a PTY the same commands open a prompt or a full-screen TUI and block forever.
Agent harnesses differ, so always pass the flags below instead of relying on that detection.

**Multiple remotes:** never run `push`, `submit`, `sync`, `rebase`, or `link` without
`--remote <name>` unless `remote.pushDefault` is configured. `checkout` and `trunk` have no
`--remote` flag and require the config.

| Always run | Never run bare | Why |
|---|---|---|
| `gh stack view --json` | `gh stack view` | opens a TUI under a PTY |
| `gh stack submit --auto` | `gh stack submit` | opens a full-screen editor under a PTY |
| `gh stack merge <target> --yes` | `gh pr merge` | `gh pr merge` cannot merge a stack |
| `gh stack init <branch>...` | `gh stack init` | prompts for branch names |
| `gh stack add <branch>` | `gh stack add` | prompts for a name, and fails even when piped |
| `gh stack checkout <target>` | `gh stack checkout` | opens a selection menu |
| `gh stack up` / `down` / `top` / `bottom` | `gh stack switch` | `switch` is menu-only |
| — | `gh stack modify` | TUI-only, no non-interactive path |

- `view --short` is safe in both modes, but it is formatted for humans. Use `--json` to parse.
- **`checkout <pr>` when a different local stack already covers those branches** cannot be forced.
  Run `gh stack unstack --local` first (this keeps the stack on GitHub), then retry.
- **Worktrees:** local stacks share one common-directory catalog. Use `--print-path` with
  navigation or explicit-target `checkout` to locate a foreign-owned branch without stealing its
  checkout. Unoccupied targets are checked out here first. Check the exit status before changing
  directories; parse only successful path-mode stdout, never status messages.

## Branch placement

Use `stack-design` for concern boundaries and ownership. Inspect `gh stack view --json` and
`git log --all -- <path>` before choosing an existing layer. In this GitHub workflow, check out the
owner, apply its authorized change, commit, rebase upstack, and return to top; do not substitute the
merge-ripple policy of `git-stack`.

```bash
gh stack down                   # or: gh stack checkout api
git add ... && git commit -m "feat(api): add user endpoint"
gh stack rebase --upstack       # replay every branch above onto the change
gh stack top                    # return to where you were
gh stack push
```

## Core loop

```bash
gh stack init auth              # create the stack and check out its branch
git add ... && git commit -m "feat(auth): add middleware"
gh stack add api                # next layer, branched from the current one
git add ... && git commit -m "feat(api): add routes"
gh stack submit --auto          # push every branch and open draft PRs
gh stack view --json            # confirm
```

Add `--open` to `submit` to create PRs ready for review instead of drafts. Branch names are
verbatim — `gh stack add refactor/foo` creates `refactor/foo`.

## Staying in sync

```bash
gh stack sync                   # fetch, reconcile with GitHub, rebase, push, refresh PR state
gh stack sync --prune           # also delete local branches for merged PRs
```

Pruning never happens without `--prune` when non-interactive. If the local and remote stacks have
diverged, `sync` prints both chains, makes no changes, and exits 0 with `Sync aborted`. After every
zero-exit sync, the required success check is that the output does **not** contain the `Sync aborted`
marker; treat the sync as aborted whenever that marker appears. `gh stack view --json` comparisons
before and after are supplemental diagnostics only and MUST NOT replace checking the marker. See
`references/troubleshooting.md`.

Pushes are atomic: every branch updates or none does. Don't add `--no-atomic` to get past a rejected
push. Find out who moved the branch first.

When the base branch of a stack is deleted, GitHub moves the stack to a new base. `push` and
`submit` then stop until `sync` or `rebase` has moved the branches. If the old base never merged,
that rebase drops its commits, and a non-interactive run needs `--accept-base-change`. Show the
user which commits would go before you ask for approval.

## Merging

Scope the merge with an argument:

```bash
gh stack merge 42 --yes          # PR #42 plus every unmerged PR below it
gh stack merge 7 --yes           # every unmerged PR in stack #7
gh stack merge 42 --yes --squash # or --merge, --rebase, --merge-method <method>
```

Pass a PR number to merge that PR and every unmerged PR below it, or a stack number to merge every
unmerged PR in that stack. The operation is all-or-nothing: if any PR in that set cannot merge,
none do.

Without a method flag the last-used method is reused. If the base branch uses a merge queue, the
stack is queued instead and the queue picks the method, ignoring any flag you passed with a
warning; queued PRs may land in separate groups.

## Reading state

`gh stack view --json` writes JSON to **stdout**. Status messages go to **stderr** — do not parse
them; branch on exit codes. See "Staying in sync" for the `sync` abort marker, the one documented
exception.

```
trunk           string
currentBranch   string
branches[]      name, head, base, isCurrent, isMerged, isQueued, needsRebase
branches[].pr   number, url, state ("OPEN" | "MERGED" | "QUEUED"); absent when no PR exists
```

`base` is the saved SHA of the parent branch that this branch was last known to contain. It may be
older than the parent's current tip. `needsRebase` is true when the current parent tip is no longer
an ancestor of the branch.

## Exit codes

| Code | Meaning | Recovery |
|---|---|---|
| 0 | Success | — |
| 1 | Generic error | Read stderr |
| 2 | Not in a stack | `gh stack init`, or `gh stack checkout <target>` |
| 3 | Rebase conflict | Follow the Exit 3 recovery below |
| 4 | GitHub API failure | Check `gh auth status`, retry |
| 5 | Invalid arguments | Fix the invocation; see `<command> --help` |
| 6 | Disambiguation required | Branch is in several stacks; check out a non-shared branch |
| 7 | Rebase already in progress | `gh stack rebase --continue` or `--abort` |
| 8 | Stack file locked | Another `gh stack` process is writing; retry after ~5s |
| 9 | Stacked PRs unavailable | Not enabled on the repository; tell the user |
| 10 | Modify recovery required | `gh stack modify --abort` |

**Exit 3 recovery:**

- After `gh stack rebase`: resolve the files, run `git add`, then
  `gh stack rebase --continue`; use `gh stack rebase --abort` to restore the stack.
- After `gh stack sync`: the stack has already been restored. Run `gh stack rebase` to recreate the
  conflict, then resolve and continue as above.

## Constraints

- Stacks are strictly linear: one parent, at most one child. Use separate stacks for parallel work.
- `rebase` and `sync` automatically update affected clean worktrees; they never auto-stash or
  create/remove worktrees. Mutations serialize across the clone, and paused operations require
  recovery in their recorded owners.
- `modify` supports distributed stack branches, but its editor remains TUI-only. Actions run in
  affected clean owners; unoccupied branches use the origin. Drop/fold source branches and
  worktrees are preserved. Recovery flags may run from any worktree and use recorded native
  operation owners; never resolve/stage in the caller's tree unless the diagnostic names it.
- There is no non-interactive reorder or removal. Errors may suggest `gh stack modify`, but it is
  TUI-only — restructure with `unstack` then `init` instead.
- PR titles and bodies are auto-generated. Use `gh pr edit` afterwards to change them.

## More detail

`gh stack <command> --help` is authoritative for flags and arguments. Note that
`gh stack help <command>` does **not** work — it prints the top-level help.

Open the reference whose trigger matches the task; no need to preload both.

- `references/commands.md` — read when a command fails unexpectedly or you need its preconditions,
  side effects, atomicity, or ordering guarantees.
- `references/troubleshooting.md` — read on a rebase conflict, after a squash-merge, on local and
  remote divergence, when restructuring a stack, or when driving stacks from another tool.

## Handoffs

- Use `stack-design` for tool-neutral layers and change ownership.

- Hand off general Git history, branching, commit, rebase, and recovery planning that does not
  involve the `gh stack` CLI to `git-planning`.
- Hand off stacked branches on Azure DevOps or plain git remotes to `git-stack`.
- Hand off pull-request content review to `pr-review`.
- Hand off live production stabilization to `incident-response`.

## Error Handling

- Branch on exit codes, not stderr text; the documented exception is `sync` (see "Staying in sync").
- If a command prompts or opens a TUI, re-run it with the non-interactive flags listed under
  "Non-interactive use"; never answer prompts by guessing.
- If stacked PRs are unavailable on the repository (exit 9), tell the user and fall back to
  `git-stack`, which builds the same layers with plain git and lands them through ordinary PRs.
