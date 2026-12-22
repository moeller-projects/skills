# Rule: Postmortem Handoff

> Impact: high

## Description

An incident ends with owned follow-ups, not with silence. Separate trigger, root cause, and contributing factors so follow-ups fix causes, not symptoms.

## Apply When

- Declaring an incident resolved, or writing the postmortem.

## Checks

- Trigger, root cause, and contributing factors are stated separately.
- Unknown root cause is admitted and tracked as a follow-up, never fabricated.
- Every follow-up has a named owner.
- `resolved` requires recovery evidence at the defined baseline/threshold for the observation window. Unresolved symptoms or unrun checks cannot be waived by approval; unknown root cause remains `monitoring` under the entrypoint's rule.
- Permanent fixes go to `operations` (infrastructure), `codebase-audit` (systemic findings), or `debugging`/`test-driven-development` (concrete code fixes).

## Anti-Pattern

"Restarted the server, closing the ticket" — no cause, no follow-up, guaranteed repeat.
