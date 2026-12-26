# Handoff Contract

`azure-devops` is the only producer for the Azure DevOps normalization contract.

## Producer Requirements

1. Emit the exact envelope shape from `assets/schemas/ado-openspec-handoff.schema.json`.
2. Set `producer` to `azure-devops` and `consumer` to `spec-writing`.
3. Set `source.read_only` to `true`.
4. Use `normalization.status = pass` only when required fields for the selected mode are present and paginated sources have no continuation token remaining.
5. Use `partial` when one requested source is unavailable but a usable contract can still be produced; preserve the available source and list missing fields/warnings.
6. Redact credentials recursively in all emitted strings, including titles, authors, linked items, history, attributes, and requested raw threads.
7. Use `fail` only with matching blocker or error output.

`consumer` should default to `spec-writing`, but the schema remains reusable for other future consumers.

## Required Fields by Mode

- `work-item` → `source.work_item_id`, `work_item.title`, `work_item.description`
- `pr-comments` → `source.pull_request_id`, `pr_comments`, `pull_request.source_branch`, `pull_request.target_branch`
- `work-item-plus-pr-comments` → both sets above

Always include:

- `pull_request` and `linked_work_items` top-level keys.
  - In PR modes, `pull_request` includes PR metadata (including source/target branches) and `linked_work_items` includes linked item details.
  - A linked item that is deleted or that the PAT can't read doesn't stop the fetch. The handoff is then `partial`, lists `linked_work_items` as missing and names the IDs in a warning.
  - In non-PR modes, these default to an empty object (`{}`) and empty array (`[]`).
- `work_item.revision` is the number of the fetched revision. The field is optional, so older handoffs stay valid.
- `work_item.comments` is always an array of normalized records containing `id`, `author`, `content`, `created_date`, and `modified_date`.
- `work_item.history` is an array of update records with `update_id`, `revision`, `revised_by`, `revised_date`, and `changed_fields`; each changed field has a `reference_name` and only the old/new values Azure DevOps supplied.
- `work_item.custom_fields` maps the reference name of each other filled text field to its text. The field is optional, so older handoffs stay valid.
- `work_item.related_work` is an array of current `System.LinkTypes.Related` links with relation type, target URL, and relation attributes.
- `work_item.links` holds every other current relation in the same shape. `System.LinkTypes.Hierarchy-Reverse` is the parent, `System.LinkTypes.Dependency-Reverse` a predecessor and `AttachedFile` an attachment. The field is optional, so older handoffs stay valid. Absence means the links are unknown, not that there are none.
- `pr_comments[*].file_path` normalized to repo-root-relative format starting with `/` when present.
- `pr_comments[*].author_id`, `author_unique_name`, and `comment_type` are optional; absent values remain valid for older handoffs.
- `pull_request.created_by` and `pull_request.is_draft` are optional; `created_by` carries the ADO creator ID, display name, and unique name when available.
- `pull_request.fork_source` names the source repository of a PR from a fork and is `null` otherwise. Absence means unknown, as in older handoffs.
- Consumer logic that distinguishes PR-author comments MUST compare stable identity IDs when both are available, not display names alone.

## Identifier Types

- `source.work_item_id` and `work_item.id` are both integer values when known, otherwise `null`.
- `source.pull_request_id` is an integer when known, otherwise `null`.
- Scripts must not emit stringified numeric identifiers in the handoff contract.
- `source.project` and `source.repository_id` accept decoded names containing spaces and Unicode, as well as escaped names from PR URLs. Slashes, backslashes, and whitespace other than ordinary spaces remain invalid. URL builders, not handoff producers, own path-segment encoding.
