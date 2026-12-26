# Write Actions

This skill supports a narrow mutation surface for Azure DevOps. It is not a general-purpose REST API writer.

## Safety Model

All write scripts are dry-run by default. A write executes only when `--confirm` is present. Run scripts with Python 3.9+ and the standard library:

```text
python scripts/create-work-item.py --organization example-org --project example-project --type Bug --title "Example dry-run"
```

Pass text that you didn't write yourself, or that holds backticks, quotes or `$`, from a UTF-8 file with `--content-file`, `--text-file` or `--description-file`. As an argument, the shell would change or run it. A preview stops at text that seems to contain a credential, without showing it. This covers comments, titles, descriptions and extra fields.

Dry-run output is a JSON action plan containing the HTTP method, URL, request body, required PAT scopes, and risk metadata. Apply the working agreement to the plan before execution: `--confirm` and `requires_confirmation` are script safeguards, not new user consent or a reason to ask again for an approved kind of action on the same target. Route only unresolved material input/target choices to the user.

## Supported Write Actions

| Action | Script | HTTP method | Required scope | Default behavior |
|---|---|---:|---|---|
| Create work item | `create-work-item.py` | POST | Work Items: Read & write / `vso.work_write` | dry-run |
| Create work item comment | `create-work-item-comment.py` | POST | Work Items: Read & write / `vso.work_write` | dry-run |
| Create pull request | `create-pull-request.py` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Change a PR description | `update-pull-request.py --description-file` | PATCH | Code: Read & write / `vso.code_write` | dry-run |
| Link a work item to an existing PR | `update-pull-request.py --work-item-id` | PATCH | Work Items: Read & write / `vso.work_write` | dry-run |
| Create new PR comment thread | `create-pr-comment.py --mode thread` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Reply to PR comment thread | `create-pr-comment.py --mode reply` | POST | Code: Read & write / `vso.code_write` | dry-run |
| Set PR thread status | `set-pr-thread-status.py` | PATCH | Documented OAuth `vso.code_write`, `vso.threads_full`; see write reference for PAT caveat | dry-run |

## Preview and result

```json
{
  "action_type": "create-work-item|create-work-item-comment|create-pull-request|update-pull-request|create-pr-comment-thread|reply-pr-comment|set-pr-thread-status",
  "dry_run": true,
  "requires_confirmation": true,
  "method": "POST|PATCH",
  "url": "https://dev.azure.com/...",
  "required_scopes": [],
  "body": {}
}
```

Status dry-runs additionally carry expected status and snapshot fingerprint in `preconditions`. Confirmed status operations emit a redacted JSON attempt/outcome/verification record even when blocked or uncertain; inspect `status_result` and `write_outcome`, not only the exit code.

## Create Work Item

Endpoint: `POST /{organization}/{project}/_apis/wit/workitems/${type}?api-version=7.1` with content type `application/json-patch+json`.

```text
python scripts/create-work-item.py --organization example-org --project example-project --type Bug --title "Checkout fails" --description "Observed during checkout."
```

For `--type Bug`, `--description` populates `Microsoft.VSTS.TCM.ReproSteps` (reproduction steps), not `System.Description`. For other types, it populates `System.Description`. The dry-run shows the exact field patch sent with `--confirm`.

Pass `--markdown` for Markdown descriptions, including bug repro steps. This adds the [field format operation](https://devblogs.microsoft.com/devops/markdown-support-arrives-for-work-items/) even for short values. Omit it for HTML. Optional fields can be supplied as a JSON object with `--fields-json`.

## Create Pull Request

Endpoint: `POST /{organization}/{project}/_apis/git/repositories/{repositoryId}/pullrequests?api-version=7.1` with content type `application/json`.

```text
python scripts/create-pull-request.py --organization example-org --project example-project --repository-id example-repo --source-branch feature/my-change --target-branch dev --draft --work-item-id 42 --title "Add checkout validation" --description "Adds validation and tests."
```

Supply `--target-branch` explicitly. Use `--draft` and `--work-item-id <positive-id>` for a linked draft. Check [isDraft and workItemRefs](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-requests/create?view=azure-devops-rest-7.1) in the preview and verify the link after creation. Branches are normalized to `refs/heads/<name>` when the prefix is omitted. The preview also stops at a description over 4,000 characters, the [limit Azure DevOps documents](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-requests/update?view=azure-devops-rest-7.1).

## Update Pull Request

Changes the description of one active PR or links one work item to it. One change per call, so the user can approve or decline each kind. It can't change the title, target, reviewers or draft state.

```text
python scripts/update-pull-request.py --pull-request-url <url> --description-file <file>
python scripts/update-pull-request.py --pull-request-url <url> --work-item-id 42
```

Unlike the other previews, this one reads the PR, so it needs `AZURE_DEVOPS_PAT`. It prints the present description or links under `current`. A new description replaces the whole text, so carry over what people added by hand. The preview shows any value after `Bearer` in the present text as `[REDACTED]`. Don't copy that placeholder. Ask the user for the original words.

After approval, repeat the call with `--confirm`. For a description also pass `--expected-sha256` with `preconditions.expected_sha256` from the approved preview. The script stops if someone changed the text since then. It writes once and reads the PR again. `result` is `updated`, `unchanged`, `present-after-uncertain-write`, `rejected` or `uncertain`. Never repeat an `uncertain` write without checking the PR.

The description uses [Pull Requests - Update](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-requests/update?view=azure-devops-rest-7.1). Azure DevOps stores the link on the work item, as an `ArtifactLink` added through [Work Items - Update](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/update?view=azure-devops-rest-7.1).

## Create Work Item Comment

Endpoint: `POST /{organization}/{project}/_apis/wit/workItems/{workItemId}/comments?api-version=7.1-preview.4` with content type `application/json`.

```text
python scripts/create-work-item-comment.py --organization example-org --project example-project --work-item-id 456 --text-file "<OS-temp>/comment.html"
```

Required scopes: Work Items: Read & write; OAuth `vso.work_write`.

## Optional Mention Helpers for Work Item Comments

Mention markup syntax:

```html
<a href="#" data-vss-mention="version:2.0,{userID}">@Name</a>
```

Generate markup from a known work-item mention identity id:

```text
python scripts/format-work-item-mention.py --mention-id 11111111-2222-3333-4444-555555555555 --display-name "Ada Lovelace"
```

Resolve a user by email through Azure DevOps identity lookup:

```text
python scripts/resolve-ado-user.py --organization example-org --email ada@example.com
```

The resolver uses Azure DevOps Identity API (`vssps.dev.azure.com/_apis/identities`) with `AZURE_DEVOPS_PAT`. It resolves `mention_id` from identity `id` (or `originId` fallback). If no user is found or multiple users match, it fails without emitting degraded mention markup.

## Create PR Comment Thread

General thread:

```text
python scripts/create-pr-comment.py --mode thread --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --content-file "<OS-temp>/comment.md"
```

Inline thread:

```text
python scripts/create-pr-comment.py --mode thread --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --content-file "<OS-temp>/comment.md" --file-path src/order.ts --side right --line 42
```

Add `--end-line` to anchor across a line range. It must be an integer greater than or equal to `--line`.

`--file-path` must be repository-root-relative (for example, `src/order.ts` or `/src/order.ts`). Filesystem absolute paths and traversal segments are rejected. `--file-path`, `--line` and `--side` work only with `--mode thread`, because a reply appears at the position of its thread.

## Reply to Existing PR Thread

```text
python scripts/create-pr-comment.py --mode reply --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --thread-id 99 --content-file "<OS-temp>/reply-99.md"
```

## Read One Thread and Set Its Status

Use the PR's **target repository** for thread endpoints, including fork PRs. Verify fix commits separately against the PR's source repository. Choose a unique temporary file for each snapshot. The writer accepts UTF-8 with or without a BOM and UTF-16 output from Windows PowerShell.

```text
python scripts/fetch-pr-comments.py --pull-request-url https://dev.azure.com/example-org/example-project/_git/example-repo/pullrequest/123 --thread-id 99 > "<OS-temp>/thread-99.json"
python scripts/set-pr-thread-status.py --pull-request-url https://dev.azure.com/example-org/example-project/_git/example-repo/pullrequest/123 --thread-id 99 --status fixed --expected-snapshot "<OS-temp>/thread-99.json"
```

The first command captures the GET result. Use the unedited output for the second command, which runs offline. Save its `preconditions.snapshot_fingerprint` separately with the reviewed target, thread and proposed status. Once an approval covers status changes on this PR, repeat the second command with `--expected-fingerprint <saved-digest> --confirm`. Use the value retained from that preview. Never generate a replacement digest from the file at confirmation time.

The writer checks the fingerprint against the canonical snapshot before authentication or HTTP. A missing fingerprint on confirmation or a mismatch blocks execution. Supplying `--expected-fingerprint` without `--confirm` checks the saved baseline offline. If the file changed, recover the original snapshot or review the change before you preview it again. A fingerprint identifies the conversation. The caller must still check that the evidence supports the requested transition.

Both targeted commands accept either a URL or `--organization`, `--project`, `--repository-id`, and `--pull-request-id`. A URL cannot be mixed with explicit target flags and ignores target environment defaults. Without a URL, flags override `ADO_ORGANIZATION`, `ADO_PROJECT`, `ADO_REPOSITORY_ID`, and `ADO_PULL_REQUEST_ID`. Resolve name/GUID aliases upstream, not during offline dry-run. IDs are positive int32 values; duplicate/unknown flags and unsafe path segments fail closed. These rules do not change the default PR-wide fetch contract.

Both commands reject identifiers that would be redacted before issuing a request. For example, a repository named `pat_tools` needs its verified repository GUID. Use the same verified identifiers for the fetch, preview and confirmation. Never substitute a redaction marker or disable credential filtering.

### Snapshot contract

The targeted GET requests only `/threads/{threadId}?api-version=7.1`; it makes no PR/work-item lookups and rejects `--include-raw-threads`. Its redacted JSON has exactly:

- `snapshot_version: 1`, `target: {organization, project, repository_id, pull_request_id}`, `thread_id`, `status`, `is_deleted`;
- `comments`, sorted by `comment_id`, excluding system chatter but retaining non-system deletion evidence
- `system_parent_ids` only when a retained comment directly references a system comment. This sorted list contains just those parent IDs so the saved snapshot can be validated without storing system messages.
- each comment: `comment_id`, `parent_comment_id`, `author_id`, `comment_type`, `content`, `is_deleted`, `published_date`, `last_updated_date`, `last_content_updated_date`.

Every nonzero parent ID must resolve in the full response, including deleted and system comments. Missing parents, cycles and duplicate IDs block snapshot creation. Fetch a new snapshot if an older file omits a referenced system parent, and review its fingerprint before confirming.

API numeric enums are canonicalized to API names. Live comments need stable author identity, content, and an edit timestamp. Omitted optional API deletion flags normalize to false. Explicit malformed values, missing comments arrays, unknown enums, and mismatched identities are rejected. This is a freshness document, not a replacement shared handoff or evidence that a finding was fixed. Keep it in OS temp storage under the caller's retention policy. The writer validates its complete canonical shape and exact target binding, and emits its SHA-256 fingerprint in the dry-run preconditions without dumping discussion text.

### Guarded status PATCH

Endpoint: `PATCH /{organization}/{project}/_apis/git/repositories/{repositoryId}/pullRequests/{pullRequestId}/threads/{threadId}?api-version=7.1`, `application/json`, body **only** `{"status":"fixed"}` (or the chosen API name).

Accepted targets: `active`, `fixed` (UI: Resolved), `wontFix`, `closed`, `byDesign`, `pending`. `unknown`, UI aliases such as `resolved`, numeric CLI targets, arbitrary JSON, and other mutations are not accepted. The caller owns status selection; a reply is not implicit authorization to resolve a thread.

Microsoft's [REST 7.1 update reference](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-request-threads/update?view=azure-devops-rest-7.1) lists OAuth scopes `vso.code_write` and `vso.threads_full`. The existing transport uses `AZURE_DEVOPS_PAT`; these OAuth names are not a verified mapping of PAT permission labels. Reuse an appropriately scoped token, report access failures, and never broaden credentials automatically or change existing writers' requirements.

With `--confirm`, the writer GETs the exact thread immediately before PATCH and compares the full canonical snapshot, not merely status. Missing/partial/malformed/deleted/system-only state blocks mutation. Changed discussion/deletion state blocks the action even if the status matches the target. An otherwise unchanged, eligible thread already at the target is a no-op; an unexpected status requiring a write blocks it. PATCH is attempted once, then followed by GET read-back. Uncertain transport/server outcomes and malformed write responses trigger GET reconciliation, **never** automatic PATCH replay.

Confirmed-operation JSON includes:

- `action_type`, `dry_run: false`, `target`, `thread_id`, `snapshot_fingerprint`;
- `status_before`, `status_proposed`, `status_observed` (the preflight observation if no PATCH was attempted, otherwise the read-back status or `null` if unavailable)
- `mutation_attempted`, `write_outcome: not-attempted|rejected|confirmed|unknown`;
- `verification: unverified|verified|read-back-failed|concurrent-change|status-mismatch`;
- `status_result: blocked|failed|unchanged|updated|observed-after-uncertain-write|uncertain`;
- diagnostic `code`, `http_status`, and `message` when applicable.

Exit zero means the requested status was observed with unchanged discussion, either by update, no-op, or uncertain-write reconciliation. `observed-after-uncertain-write` retains `write_outcome: unknown`; it is not proof this invocation caused the change. A successful PATCH followed by failed verification retains `mutation_attempted: true` and its known write outcome. Re-fetch before considering another attempt; keep successful replies and retry only a currently authorized status action. An auth/input blocker before attempt may use the ordinary BLOCKER/ERROR format instead.

The API documents no atomic If-Match/ETag precondition. Pre/post reads narrow but cannot eliminate concurrent-write races; unexpected read-back discussion changes are reported without rollback. Resolving a thread may satisfy a comment-resolution policy and permit existing auto-complete/merge automation. Disclose that consequence; this helper does not complete PRs, change policies, or toggle auto-complete.

## Explicitly Unsupported

- Delete work items, or update them beyond linking a PR
- Approve/reject PRs
- Complete, abandon, or merge PRs
- Add reviewers or change branch policies
- Arbitrary REST endpoint execution
