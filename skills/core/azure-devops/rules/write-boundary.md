# Rule: Write Boundary

> Impact: critical

## Description

Write-mode support is limited to a fixed set of dry-run-first Azure DevOps scripts for creation, a PR's description or work-item link, and snapshot-bound PR thread status with explicit confirmation gates and least-privilege scope handling.

## Apply When

- Implementing, extending, or reviewing any write-mode behavior in `azure-devops`.

## Checks

- Supported write behavior stays limited to `scripts/create-work-item.py`, `scripts/create-work-item-comment.py`, `scripts/create-pull-request.py`, `scripts/update-pull-request.py`, `scripts/create-pr-comment.py`, and `scripts/set-pr-thread-status.py`.
- Status changes follow the fixed status-only PATCH, complete expected-snapshot, and read-back/reconciliation contract in `references/write-actions.md`; they never occur as an implicit side effect of posting a reply.
- `scripts/update-pull-request.py` changes one description or adds one link per call, stops if the description changed since the preview, and reads the result back.
- Write scripts default to dry-run and require `--confirm` for execution.
- Dry-runs emit a JSON action plan before any mutation.
- Scripts use fixed Azure DevOps endpoint templates only.
- Scripts do not accept arbitrary URLs, arbitrary HTTP methods, DELETE, or PR vote/merge/abandon operations.
- Text to publish passes the credential check before the preview, and can come from a file.
- Scripts never echo PATs and require least-privilege PAT scopes.

## Anti-Pattern

Introducing a generic write client or broad mutation command that can hit arbitrary Azure DevOps endpoints.
