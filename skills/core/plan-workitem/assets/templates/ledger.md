# Ledger <id>: <work-item title>

Append a new entry for each run. Never edit an earlier one. The latest `plan` entry decides whether a build may start.

## <ISO timestamp> plan

```text
phase: planned|blocked
work_item: <id, revision, fetch time>
linked_sources: <ID and revision of each linked item that sets a limit for this one, or none>
source: <organization, project, repository and how each was resolved>
normalization: <pass or partial, with missing fields>
workspace: <absolute path, branch, origin, owner and creation time>
base: <repository, ref and start SHA>
pr_target: <repository and refs/heads/branch>
push_destination: <remote and branch>
output: openspec|freeform, <reason>
spec: <path, or OpenSpec change name, planning root and whether this or an earlier planning run for the item created it>
graph: <path>
spec_commit: include|local-only
local_paths: <planning files that stay uncommitted>
approvals: <action, target, granted or declined, and where the user said so>
blocked_tasks: <task ID and the decision or work item it waits on, or none>
review: <verdict, path, rounds and open findings>
next: <first unresolved step>
```

### Scope

IN, OUT, decisions with their rationale, and open questions with owners. Include the output block from `mvp-scope`.

### Alignment

The complete table from `work-item-alignment`, the reverse mapping and any owner acknowledgment of a scope change.
