# Rule: Handoff Consumption

> Impact: critical

## Description

When input arrives as an azure-devops handoff JSON rather than freeform text, apply these constraints:

- Reject the input if the JSON is malformed or if `producer` is not `azure-devops`.
- Require a nonempty `work_item.title` and `work_item.description`. For a Bug with an empty description, use its nonempty `work_item.repro_steps` as the description.
- Read `work_item.custom_fields` as part of the item. Teams keep criteria and limits there under their own field names, and a name can be a GUID, so read the text.
- An empty `work_item.acceptance_criteria` doesn't mean that the item has no criteria. Every testable sentence in the item counts as a criterion, as `work-item-alignment` defines it. Keep the sentence's source field with it.
- Treat `pr_comments` as review context only — never promote a PR comment into a functional requirement.
- Never invent requirements that are not supported by the handoff or direct input; if no field states anything testable, leave the AC section incomplete and list the gap as an open question.
- Check available sources for missing facts. Record unavailable fields as gaps and take unresolved scope or policy decisions to the user.
- Use `work-item-alignment` for the authoritative baseline, source freshness, scope-owner acknowledgment, and bidirectional mapping; fold that evidence into the spec/report.

## Apply When

- Input is a JSON object with a `producer` field.

## Anti-Pattern

Treating PR comment content as authoritative requirements, or fabricating requirements to fill gaps in the handoff.
