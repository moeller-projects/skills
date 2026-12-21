---
name: azure-devops
description: Use when fetching, parsing, normalizing, or narrowly creating approved Azure DevOps work items and pull request artifacts, changing an approved PR thread status, or locating the active pull request for a git branch. Do not use when the task targets GitHub PR review, destructive Azure DevOps actions, or OpenSpec authoring.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Azure DevOps
  version: "3.0.0"
  summary: Resolve and fetch Azure DevOps artifacts; create approved artifacts and change PR thread status through guarded, dry-run-first writes.
---

# Azure DevOps

## Purpose

Fetch Azure DevOps work item and pull request discussion data through read-only flows, normalize the result, and emit a stable handoff contract for downstream skills. For explicitly requested writes, create supported artifacts or change one PR thread status through dedicated dry-run-first scripts. Status writes require a complete expected conversation snapshot; selection and resolution reasoning belong to the caller.


## Read Workflow

1. Identify the source mode: `work-item`, `pr-comments`, or `work-item-plus-pr-comments`.
2. Follow the read-identity policy in `references/workflow.md`: resolve missing identifiers from supplied inputs and checkout context, verify with targeted GET-only reads, and continue without routine organization/project/repository or single-match PR confirmation. Use `clarify-change` only for genuine input/target ambiguity left afterward; authentication uses secure input, not an interview.
3. Validate required identifiers and authentication. Accept explicit identifiers, a PR URL, or a PR ID plus resolved repository identifiers.
4. Fetch and normalize Azure DevOps data with GET-only scripts, including work-item comments, update history, related-work links, and PR threads.
5. Emit contract JSON and stop. For a targeted freshness read, `scripts/fetch-pr-comments.py --thread-id <id>` instead emits the canonical snapshot documented in `references/write-actions.md`, without PR/work-item lookups. Do not draft specs or take write actions.

## Write Workflow

1. Use `workflow-authorization` to establish the requested supported action and exact target/payload scope.
2. Build and inspect a dry-run action plan first: method, URL path, body, required PAT scopes, and risk level. Request only missing permission against that plan; an existing grant for that exact action/target/payload needs no repeat confirmation.
3. Keep the script's execution safeguard: no write without `--confirm`. The flag is not a substitute for authorization.
4. Run the supported Python scripts with `python` when the user explicitly requests the corresponding write action:
   - `scripts/create-work-item.py`
   - `scripts/create-work-item-comment.py`
   - `scripts/create-pull-request.py`
   - `scripts/create-pr-comment.py`
   - `scripts/set-pr-thread-status.py` (status PATCH only, with the preview's `--expected-fingerprint` required for confirmation as described in `references/write-actions.md`)
5. Do not create generic Azure DevOps API clients that can call arbitrary endpoints.
6. Never delete artifacts, vote on, merge, complete, or abandon PRs via this skill. Thread resolution can unblock existing merge automation; disclose that consequence in the action preview.

7. When creating an inline PR comment thread, supply `--file-path` as a path relative to the repository root and starting with `/` (e.g., `/src/order.ts`). The script normalizes equivalent inputs to this format. Filesystem absolute paths and path traversal segments are invalid and will prevent the thread from anchoring to the diff.

## Supported Write Actions

| Action | Script | HTTP method | Required scope | Default behavior |
|---|---|---:|---|---|
| Create work item | `create-work-item.py` | POST | Work Items: Read & write / `vso.work_write` | dry-run |
| Create work item comment | `create-work-item-comment.py` | POST | Work Items: Read & write / `vso.work_write` | dry-run |
| Create pull request | `create-pull-request.py` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Create new PR comment thread | `create-pr-comment.py --mode thread` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Reply to PR comment thread | `create-pr-comment.py --mode reply` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Set PR thread status | `set-pr-thread-status.py` | PATCH | Documented OAuth `vso.code_write`, `vso.threads_full`; see write reference for PAT caveat | dry-run |

## Handoffs

- Use `workflow-authorization` for grants, missing permission, and external-write boundaries; identity resolution alone grants no writes or test/build/restore execution.
- Use `clarify-change` for material target/input choices unresolved by read-only evidence, then resume this workflow.
- Handoff to `spec-writing` when the normalized work item or PR context should be turned into a spec or OpenSpec proposal.
- Stop after emitting the shared handoff contract; downstream interpretation belongs to the receiving skill. Requirement/AC fulfillment belongs to `work-item-alignment`, not normalization.

## Output Contract

Normal reads return the shared handoff envelope; `--thread-id` freshness reads return a versioned canonical snapshot instead. Write dry-runs return the write action envelope:

```json
{
  "action_type": "create-work-item|create-work-item-comment|create-pull-request|create-pr-comment-thread|reply-pr-comment|set-pr-thread-status",
  "dry_run": true,
  "requires_confirmation": true,
  "method": "POST|PATCH",
  "url": "https://dev.azure.com/...",
  "required_scopes": [],
  "body": {}
}
```

Status dry-runs additionally carry expected status and snapshot fingerprint in `preconditions`. Confirmed status operations emit a redacted JSON attempt/outcome/verification record even when blocked or uncertain; inspect `status_result` and `write_outcome`, not only the exit code. See `references/write-actions.md` for exact fields and recovery.

## Blocker Format

```text
BLOCKER:
code: <MISSING_INPUT|MISSING_AUTH|INVALID_PR_URL|INVALID_REMOTE_URL|WRITE_CONFIRMATION_REQUIRED>
required_input:
- ...
next_question: ...
```

## Error Format

```text
ERROR:
code: <FETCH_FAILED|PARSE_FAILED|NORMALIZATION_FAILED|WRITE_FAILED>
stage: <fetch|parse|normalize|emit|write>
message: ...
recovery: ...
```

## Human-in-the-Loop

Use `references/workflow.md` for read identity and `clarify-change` for remaining
material choices. Use `workflow-authorization` for the matching write or raw-thread
disclosure grant; an exact explicit request already counts. Raw payloads remain
redacted, and writers remain dry-run-first with `--confirm`.

The dry-run envelope's `requires_confirmation: true` describes the script guard,
not a demand for a second human ritual after an unchanged action was authorized.

## Assets

- `assets/templates/handoff.json` — read when emitting a canonical handoff envelope.
- `assets/templates/blocker.txt` — read when formatting a missing-input, auth, or confirmation blocker.
- `assets/templates/error.txt` — read when formatting fetch, parse, normalization, emit, or write errors.

## References

- `references/workflow.md` — read before resolving work-item/PR identity, choosing a branch's PR, or implementing/troubleshooting the staged read flow.
- `references/write-actions.md` — read before any supported write workflow.
- `references/auth-and-safety.md` — read when handling PATs or authorization boundaries.
- `references/normalization-rules.md` — read when normalizing Azure DevOps payloads.
- `references/handoff-contract.md` — read when producing or consuming the handoff contract.
- `references/end-to-end.md` — read for a complete fetch-to-handoff walkthrough.
- `references/rule-order.md` — read when ordering read/write processing stages.

## Scripts

- `scripts/generate-handoff.py` — run for normal end-to-end reads.
- `scripts/fetch-work-item.py` and `scripts/fetch-pr-comments.py` — run as GET-only primitive fetches; use the latter's `--thread-id` for an exact, redacted freshness snapshot, not with `--include-raw-threads`.
- `scripts/normalize-work-item.py` — run when normalizing a fetched work-item payload.
- `scripts/emit-handoff.py` — run when assembling and validating already-fetched/normalized inputs.
- `scripts/parse-pr-url.py` — run when parsing a PR URL without fetching.
- `scripts/parse-git-remote.py` — read a remote URL from stdin when mapping an Azure DevOps checkout; never pass a credential-bearing URL as an argument.
- `scripts/find-pull-request.py` — list PRs whose source branch matches the current local branch (GET only).
- `scripts/validate-handoff.py` — run when validating a handoff JSON contract.
- `scripts/ensure-env.py` — run before a network operation to check PAT availability.
- `scripts/format-work-item-mention.py` and `scripts/resolve-ado-user.py` — run when formatting a mention or resolving an Azure DevOps identity.
- `scripts/create-work-item.py`, `scripts/create-work-item-comment.py`, `scripts/create-pull-request.py`, and `scripts/create-pr-comment.py` — run for explicitly requested, guarded dry-run-first writes.
- `scripts/set-pr-thread-status.py` — run for an explicitly authorized, snapshot-bound thread status change; dry-run first and retain its attempt/verification result on failure.
- `scripts/_pr_threads.py` — import for fixed-target parsing, canonical snapshots, and their fingerprint; do not run directly.
- `scripts/_ado_lib.py` — import as shared transport/auth/redaction helpers; opt into typed failures only when the caller owns reconciliation. Do not run directly.

## Example Inputs and Schema

- `assets/examples/work-item-only.json` — read when inspecting a normalized work-item example.
- `assets/examples/pr-comments-only.json` — read when inspecting a normalized PR-comments example.
- `assets/examples/work-item-plus-pr-comments.json` — read when inspecting a combined normalized example.
- `assets/schemas/ado-openspec-handoff.schema.json` — read when validating the handoff contract schema.

## Rules

- `rules/read-only-boundary.md` — read before read-only fetches.
- `rules/write-boundary.md` — read before write workflows.
- `rules/normalization-precedence.md` — read when resolving competing normalized field sources.

## Tests

- `tests/validation-checklist.md` — read when manually checking the skill; do not execute test steps unless the user explicitly requests test execution.
- `tests/run-validation.py` — run only when the user explicitly requests test execution; dependency restore, build, and test authorization remains separate.
- `tests/goldens.json` — read when comparing dry-run write output to the pre-refactor baseline; change only for intentional output changes.
- `tests/test-pr-thread-status.py` — read for focused snapshot/status regression coverage; run only with explicit test permission, directly or through `tests/run-validation.py`.
