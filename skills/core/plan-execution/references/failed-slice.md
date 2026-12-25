# A slice that stays red

Leftover edits would let the next task pass locally and break its commit. Take them out first.

1. Run `git add -N -- <new files>`, then `git diff --binary HEAD -- <files of this slice> > <patch>`. Keep the patch next to the ledger.
2. Run `git apply -R <patch>` and `git reset -q -- <files of this slice>`. `git status --short` must show only changes that were there before the slice. `git apply <patch>` brings the edits back.
3. Mark the task as blocked in the ledger, with the patch path, the attempts and the last error. Continue only with tasks that don't depend on it.

The patch holds every uncommitted edit in those files, not only this slice's. If one of them also has uncommitted edits from someone else, or from an earlier task that wasn't committed, change nothing. Stop and ask the user.
