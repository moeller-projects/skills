# Rule: Mitigate First

> Impact: critical

## Description

Stop the bleeding before diagnosing the wound. Root-cause analysis during an active outage burns the time mitigation would have saved.

## Apply When

- Any live incident where impact is ongoing.

## Checks

- A mitigation (rollback, flag, failover, rate limit) is attempted or explicitly ruled out before root-cause work begins.
- Prefer reversible mitigations. Record the target, rollback path, security safeguards and stop condition. Check production approval even during an urgent incident.
- Only one mitigation variable changes at a time. Containment of a suspected breach is the exception, see `rules/suspected-breach.md`.

## Anti-Pattern

Reading stack traces for forty minutes while a known-good rollback sits unused.
