# Normalization Rules

## Work Item Fields

- `revision` ← `rev`
- `title` ← `fields.System.Title`
- `description` ← `fields.System.Description`, falling back to `repro_steps` for a bug with an empty description
- `acceptance_criteria` ← `fields.Microsoft.VSTS.Common.AcceptanceCriteria`, then `fields.Custom.AcceptanceCriteria`
- `repro_steps` ← bug-only `fields.Microsoft.VSTS.TCM.ReproSteps`, then `fields.Custom.ReproSteps`
- `system_info` ← bug-only `fields.Microsoft.VSTS.TCM.SystemInfo`, then `fields.Custom.SystemInfo`
- `custom_fields` ← every other text field outside `System.`, `Microsoft.` and `WEF_`, by reference name. Teams keep criteria or limits there under their own names, and Azure DevOps can replace the name with a GUID, so read the text and not only the name.
- `tags` ← `fields.System.Tags`
- `state` ← `fields.System.State`

## PR Comment Fields

- Flatten thread comments into individual comment records.
- Preserve `thread_id`, `comment_id`, author, content, file path, side, line range, and timestamps.
- Normalize `file_path` to a repository-root-relative path that always starts with `/`.
- Preserve each comment's optional `author_id`, `author_unique_name`, and `comment_type`; older payloads may omit them.
- Mark deleted comments with `comment_is_deleted: true`; do not drop them silently.

## PR Metadata Fields

- Include `pull_request.source_branch` and `pull_request.target_branch` from the PR details payload.
- Include `pull_request.fork_source` from `forkSource.repository` with its ID and name, or `null` for a PR within one repository.
- Include `linked_work_items` entries with each linked work item `id`, `title`, `type`, `state`, and `url`.
- `fetch-pr-comments.py` lists the IDs of linked items that it couldn't read in `unavailable_work_items`. Report them. Never treat them as items without a link.

## Text Handling

- Preserve Markdown fields identified by `multilineFieldsFormat` and comments marked `format: markdown`, including code and generics. Redact secrets in either format.
- With no format marker, extract text only from recognizable HTML markup. Preserve other text, including whitespace, entities, generic types and names such as `AZURE_DEVOPS_PAT` and `pat_helper`. Always redact the configured secret value.
- Extract HTML text with table cell boundaries, link targets and image markers.
- Preserve line breaks from paragraph and list tags where possible.
- Redact obvious bearer tokens and PAT-like values before emitting the contract.
