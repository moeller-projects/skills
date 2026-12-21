# Rule: Diff and Versioning

> Impact: medium

## Description

Track material spec changes so reviewers can see what changed, why it changed, and whether version or approval state should move.

## Apply When

- Existing specs are being revised or compared.

## Checks

- Material scope or contract changes are called out explicitly.
- Versioning or change notes reflect the significance of the diff.
- Apply requested targeted revisions without an extra overwrite ceremony; `workflow-authorization` governs any unrequested wholesale replacement. Preserve user-owned and unrelated content.
- For work-item scope deltas, use `work-item-alignment` rather than treating a rewritten spec as new source authority.

## Anti-Pattern

Overwriting requirements in place without documenting what changed or the impact on implementation.
