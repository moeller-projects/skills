# Incident Response — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger Check

- [ ] Task involves a live incident, incident triage, or a postmortem of a real incident.
- [ ] Task is NOT a planned deployment (`operations`), a non-urgent defect (`codebase-audit`), or pure documentation (`technical-writing`).

## Declaration Check

- [ ] Severity is declared as SEV1, SEV2, or SEV3 with current impact.
- [ ] Uncertain severity was declared at the higher tier.
- [ ] Incident lead and channel are named for live incidents.

## Mitigation Check

- [ ] Mitigation precedes root-cause analysis on the timeline.
- [ ] Each production or destructive mitigation had approval and a recovery path with security safeguards.
- [ ] One variable changed at a time; each attempt and effect recorded.
- [ ] "No safe mitigation exists" was stated explicitly when applicable, not skipped.

## Suspected Breach Check

- [ ] Access logs and a snapshot were saved before a rollback, restart or rebuild, or the timeline says what evidence was lost and why.
- [ ] Exposed credentials were revoked, not only removed from the code.
- [ ] The security contact was told, and the legal or privacy contact when personal data may be affected.

## Timeline Check

- [ ] Every entry has a UTC timestamp, an actor, and an action or observation.
- [ ] Reconstructed entries are marked as estimates.

## Comms Check

- [ ] Updates state impact, current action, and next update time.
- [ ] Suspected causes are labeled suspected; no blame appears anywhere.
- [ ] Published external communications had an exact audience/channel/payload grant; a draft was not treated as publication.

## Closure Check

- [ ] Trigger, root cause, and contributing factors are stated separately.
- [ ] Unknown root cause is admitted as unknown — never fabricated.
- [ ] Every follow-up has an owner.
- [ ] `resolved` includes `recovery: verified` and observed baseline/threshold/window evidence; unresolved symptoms or unrun checks cannot be waived by approval.
- [ ] UTF-8 artifacts validate independently of the process's stdin encoding; non-UTF-8 process configuration does not reject verified recovery or bypass unverified-recovery rejection.
- [ ] Unknown root cause remains `monitoring` with a symptom/baseline/threshold rule and owned investigation.
- [ ] Permanent fixes go to `operations`, `codebase-audit`, or concrete-code `debugging`/`test-driven-development` as appropriate.
