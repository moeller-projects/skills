# Write Actions

This skill supports a narrow mutation surface for Azure DevOps. It is not a general-purpose REST API writer.

## Safety Model

All write scripts are dry-run by default. A write executes only when `--confirm` is present. Run scripts with Python 3.9+ and the standard library:

```text
python scripts/create-work-item.py --organization example-org --project example-project --type Bug --title "Example dry-run"
```

Dry-run output is a JSON action plan containing the HTTP method, URL, request body, required PAT scopes, and risk metadata. Apply `workflow-authorization` to the plan before execution: `--confirm` and `requires_confirmation` are script safeguards, not new user consent or a reason to repeat an unchanged exact-action approval. Route only unresolved material input/target choices to `clarify-change`.

## Create Work Item

Endpoint: `POST /{organization}/{project}/_apis/wit/workitems/${type}?api-version=7.1` with content type `application/json-patch+json`.

```text
python scripts/create-work-item.py --organization example-org --project example-project --type Bug --title "Checkout fails" --description "Observed during checkout."
```

For `--type Bug`, `--description` populates `Microsoft.VSTS.TCM.ReproSteps` (reproduction steps), not `System.Description`. For other types, it populates `System.Description`. The dry-run shows the exact field patch sent with `--confirm`.

Optional fields can be supplied as a JSON object with `--fields-json`.

## Create Pull Request

Endpoint: `POST /{organization}/{project}/_apis/git/repositories/{repositoryId}/pullrequests?api-version=7.1` with content type `application/json`.

```text
python scripts/create-pull-request.py --organization example-org --project example-project --repository-id example-repo --source-branch feature/my-change --target-branch main --title "Add checkout validation" --description "Adds validation and tests."
```

Branches are normalized to `refs/heads/<name>` when the prefix is omitted.

## Create Work Item Comment

Endpoint: `POST /{organization}/{project}/_apis/wit/workItems/{workItemId}/comments?api-version=7.1-preview.4` with content type `application/json`.

```text
python scripts/create-work-item-comment.py --organization example-org --project example-project --work-item-id 456 --text "<p>Ready for validation.</p>"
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
python scripts/create-pr-comment.py --mode thread --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --content "Please consider extracting this validation."
```

Inline thread:

```text
python scripts/create-pr-comment.py --mode thread --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --content "This branch needs a null guard." --file-path src/order.ts --side right --line 42
```

Add `--end-line` to anchor across a line range. It must be an integer greater than or equal to `--line`.

`--file-path` must be repository-root-relative (for example, `src/order.ts` or `/src/order.ts`). Filesystem absolute paths and traversal segments are rejected.

## Reply to Existing PR Thread

```text
python scripts/create-pr-comment.py --mode reply --organization example-org --project example-project --repository-id example-repo --pull-request-id 123 --thread-id 99 --content "Fixed in the latest push."
```

## Read One Thread and Set Its Status

Use the PR's **target repository** for thread endpoints, including fork PRs. Verify fix commits separately against the PR's source repository. Capture the targeted fetch's stdout in an OS-temp snapshot file:

```text
python scripts/fetch-pr-comments.py --pull-request-url https://dev.azure.com/example-org/example-project/_git/example-repo/pullrequest/123 --thread-id 99
python scripts/set-pr-thread-status.py --pull-request-url https://dev.azure.com/example-org/example-project/_git/example-repo/pullrequest/123 --thread-id 99 --status fixed --expected-snapshot "<OS-temp>/thread-99.json"
```

The first command is GET-only and produces the file content; the second is an offline dry-run, not a write. After exact authorization, repeat the second command with `--confirm`. The caller must capture the first command's output into the named file; do not hand-author an expected snapshot or silently replace it after approval.

Both targeted commands accept either a URL or `--organization`, `--project`, `--repository-id`, and `--pull-request-id`. A URL cannot be mixed with explicit target flags and ignores target environment defaults. Without a URL, flags override `ADO_ORGANIZATION`, `ADO_PROJECT`, `ADO_REPOSITORY_ID`, and `ADO_PULL_REQUEST_ID`. Resolve name/GUID aliases upstream, not during offline dry-run. IDs are positive int32 values; duplicate/unknown flags and unsafe path segments fail closed. These rules do not change the default PR-wide fetch contract.

### Snapshot contract

The targeted GET requests only `/threads/{threadId}?api-version=7.1`; it makes no PR/work-item lookups and rejects `--include-raw-threads`. Its redacted JSON has exactly:

- `snapshot_version: 1`, `target: {organization, project, repository_id, pull_request_id}`, `thread_id`, `status`, `is_deleted`;
- `comments`, sorted by `comment_id`, excluding system chatter but retaining non-system deletion evidence;
- each comment: `comment_id`, `parent_comment_id`, `author_id`, `comment_type`, `content`, `is_deleted`, `published_date`, `last_updated_date`, `last_content_updated_date`.

API numeric enums are canonicalized to API names. Live comments need stable author identity, content, and an edit timestamp. Omitted optional API deletion flags normalize to false; explicit malformed values, missing comments arrays, duplicate IDs, unknown enums, and mismatched identities are rejected. This is a freshness document, not a replacement shared handoff or evidence that a finding was fixed. Keep it in OS temp storage under the caller's retention policy. The writer validates its complete canonical shape and exact target binding, and emits its SHA-256 fingerprint in the dry-run preconditions without dumping discussion text.

### Guarded status PATCH

Endpoint: `PATCH /{organization}/{project}/_apis/git/repositories/{repositoryId}/pullRequests/{pullRequestId}/threads/{threadId}?api-version=7.1`, `application/json`, body **only** `{"status":"fixed"}` (or the chosen API name).

Accepted targets: `active`, `fixed` (UI: Resolved), `wontFix`, `closed`, `byDesign`, `pending`. `unknown`, UI aliases such as `resolved`, numeric CLI targets, arbitrary JSON, and other mutations are not accepted. The caller owns status selection; a reply is not implicit authorization to resolve a thread.

Microsoft's [REST 7.1 update reference](https://learn.microsoft.com/en-us/rest/api/azure/devops/git/pull-request-threads/update?view=azure-devops-rest-7.1) lists OAuth scopes `vso.code_write` and `vso.threads_full`. The existing transport uses `AZURE_DEVOPS_PAT`; these OAuth names are not a verified mapping of PAT permission labels. Reuse an appropriately scoped token, report access failures, and never broaden credentials automatically or change existing writers' requirements.

With `--confirm`, the writer GETs the exact thread immediately before PATCH and compares the full canonical snapshot, not merely status. Missing/partial/malformed/deleted/system-only state blocks mutation. Changed discussion/deletion state blocks the action even if the status matches the target. An otherwise unchanged, eligible thread already at the target is a no-op; an unexpected status requiring a write blocks it. PATCH is attempted once, then followed by GET read-back. Uncertain transport/server outcomes and malformed write responses trigger GET reconciliation, **never** automatic PATCH replay.

Confirmed-operation JSON includes:

- `action_type`, `dry_run: false`, `target`, `thread_id`, `snapshot_fingerprint`;
- `status_before`, `status_proposed`, `status_observed`;
- `mutation_attempted`, `write_outcome: not-attempted|rejected|confirmed|unknown`;
- `verification: unverified|verified|read-back-failed|concurrent-change|status-mismatch`;
- `status_result: blocked|failed|unchanged|updated|observed-after-uncertain-write|uncertain`;
- diagnostic `code`, `http_status`, and `message` when applicable.

Exit zero means the requested status was observed with unchanged discussion, either by update, no-op, or uncertain-write reconciliation. `observed-after-uncertain-write` retains `write_outcome: unknown`; it is not proof this invocation caused the change. A successful PATCH followed by failed verification retains `mutation_attempted: true` and its known write outcome. Re-fetch before considering another attempt; keep successful replies and retry only a currently authorized status action. An auth/input blocker before attempt may use the ordinary BLOCKER/ERROR format instead.

The API documents no atomic If-Match/ETag precondition. Pre/post reads narrow but cannot eliminate concurrent-write races; unexpected read-back discussion changes are reported without rollback. Resolving a thread may satisfy a comment-resolution policy and permit existing auto-complete/merge automation. Disclose that consequence; this helper does not complete PRs, change policies, or toggle auto-complete.

## Explicitly Unsupported

- Delete or update work items
- Approve/reject PRs
- Complete, abandon, or merge PRs
- Add reviewers or change branch policies
- Arbitrary REST endpoint execution
