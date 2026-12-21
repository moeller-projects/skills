# Rule: Decision Readiness

> Impact: high

## Description

End with a recommendation that is specific enough to decide on, including the reason it wins and what should happen next.

## Apply When

- The user needs a plan, recommendation, or critique output.

## Checks

- MUST state the recommended path and why it is preferred now.
- Include concrete next steps and unresolved blockers; use `clarify-change` for human decisions and `workflow-authorization` for execution permissions.
- Return settled decisions to the active caller; do not add a generic confirmation gate.

## Anti-Pattern

Ending with broad observations that leave the user unsure what to do next.
