# Rule: Handoff Consumption

> Impact: critical

## Description

When input arrives as an azure-devops handoff JSON rather than freeform text, apply these constraints:

- Reject the input if the JSON is malformed or if `producer` is not `azure-devops`.
- Require a nonempty `work_item.title` and `work_item.description`. For a Bug with an empty description, use its nonempty `work_item.repro_steps` as the description.
- Treat `pr_comments` as review context only — never promote a PR comment into a functional requirement.
- Never invent requirements that are not supported by the handoff or direct input; if acceptance criteria are missing, leave the AC section incomplete and list the gap as an open question.
- Inspect available sources for missing facts; record unavailable fields as gaps, not placeholder requirements. Route material human decisions with the user.
- Use `work-item-alignment` for the authoritative baseline, source freshness, scope-owner acknowledgment, and bidirectional mapping; fold that evidence into the spec/report.

## Apply When

- Input is a JSON object with a `producer` field.

## Anti-Pattern

Treating PR comment content as authoritative requirements, or fabricating requirements to fill gaps in the handoff.
