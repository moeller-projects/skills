# Planning with OpenSpec

Planning ends with a complete, unimplemented change. `build-workitem` applies, verifies and archives it.

## Choose the output

1. Run `openspec list --json` and check the returned `root`. OpenSpec is available when the CLI works and the repository, or a store the user chose, has a planning root. An installed CLI or skill alone proves neither. A root whose `source` is `implicit` is only the current directory, not a planning root.
2. Use the first row that matches and record the reason in the ledger.

| Situation | Output |
| --- | --- |
| The user asked for freeform and repository policy allows it | Freeform |
| OpenSpec is available | OpenSpec |
| Configuration is malformed, a declared store is unresolved or the root is ambiguous | Blocked. Report what you found. |
| A planning root exists, such as `openspec/` with `specs/` or `changes/`, but the CLI is unusable | Ask. Offer to wait while the user makes the CLI available (recommended), write the files with the offline format in `spec-writing`, or use freeform for this item. Say that the offline format still needs the CLI later, to validate and archive the change before publication. |
| The user or repository policy requires OpenSpec, but there is no planning root | Ask about setup, another store or a permitted fallback. |
| Anything else | Freeform |

Never install the CLI, run `openspec init` or create a planning root without consent.

## Create or reuse the change

1. Read the active changes and existing specs in the chosen root. Pass the same `--store <id>` to every later command if the change lives in a store.
2. Reuse a change only when it is already tied to this work item. Ask if that is unclear. Never adopt changes in bulk. If this item's change is already archived, leave the archive alone and create a follow-up change against the updated main specs.
3. Otherwise run `openspec new change <name>`. Use a short kebab-case name with the work-item ID where convention permits. Record in the ledger that this run created it.
4. Don't start with `skill://openspec-new-change`. It stops after an empty scaffold and waits for the user, so planning would end without a spec. Use it only when repository policy requires it. In that case append `phase: blocked` with the scaffold path and the first missing artifact, and resume from that change when the user continues.

## Write the artifacts

1. Run `openspec status --change <name> --json` for the artifact order and paths, then `openspec instructions <artifact> --change <name> --json` before writing each one. The returned paths and templates win over any assumed layout.
2. Use `spec-writing` for the content. Write every artifact the schema requires. Follow repository gates, and add no approval step of your own.
3. Derive `tasks.md` from the task graph with the same task IDs. A follow-up change lists only its own tasks, not the ones an archived change delivered. The graph stays the source for task definitions, so change the graph first and then the checklist.
4. When resuming, keep a completed marker only if a commit or check supports it. Leave unexecuted checks unticked. Reconcile progress recorded elsewhere before regenerating the checklist.
5. Run `openspec validate <name> --strict` and fix what it reports. The plan review runs this again after its last fix. A valid change can still miss a requirement.
