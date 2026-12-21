# Rule: Policy Gates

> Impact: high

## Description

Identify any governance, compliance, safety, or approval gates that must be satisfied before implementation proceeds.

## Apply When

- The work is subject to process, policy, or risk review.

## Checks

- Name actual policy-required approvals; ordinary source/evidence review is automatic, not a new human checkpoint.
- Separate blocking gates from optional follow-ups. `workflow-authorization` handles permission reuse; `clarify-change` handles material human decisions.

## Anti-Pattern

Treating policy-sensitive requirements as normal backlog items with no explicit gate.
