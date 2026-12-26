# A slice that stays red

Leftover edits would let the next task pass locally and break its commit. Take them out first.

1. Run `git add -N -- <new files>`, then `git diff --binary HEAD -- <files of this slice> > <patch>`. Keep the patch next to the ledger.
2. Run `git apply -R <patch>` and `git reset -q -- <files of this slice>`. `git status --short` must show only changes that were there before the slice. `git apply <patch>` brings the edits back.
3. Mark the task as blocked in the ledger, with the patch path, the attempts and the last error. Continue only with tasks that don't depend on it.

If one of the files also holds someone else's uncommitted edits, change nothing. Stop and ask the user.
