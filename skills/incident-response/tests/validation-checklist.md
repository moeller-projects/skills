# Incident Response — Validation Checklist

Run this checklist before accepting an incident artifact as complete.

## Trigger Check

- [ ] Task involves a live incident, incident triage, or a postmortem of a real incident.
- [ ] Task is NOT a planned deployment (`operations`), a non-urgent defect (`codebase-audit`), or pure documentation (`technical-writing`).

## Declaration Check

- [ ] Severity is declared as SEV1, SEV2, or SEV3 with current impact.
- [ ] Uncertain severity was declared at the higher tier.
- [ ] Incident lead and channel are named for live incidents.

## Mitigation Check

- [ ] Mitigation precedes root-cause analysis on the timeline.
- [ ] Executed production/destructive mitigations had matching grants assessed by `workflow-authorization`; rollback/security safeguards are preserved.
- [ ] One variable changed at a time; each attempt and effect recorded.
- [ ] "No safe mitigation exists" was stated explicitly when applicable, not skipped.

## Timeline Check

- [ ] Every entry has a UTC timestamp, an actor, and an action or observation.
- [ ] Reconstructed entries are marked as estimates.

## Comms Check

- [ ] Updates state impact, current action, and next update time.
- [ ] Suspected causes are labeled suspected; no blame appears anywhere.
- [ ] Published external communications had an exact audience/channel/payload grant; a draft was not treated as publication.
- [ ] Material human choices use `clarify-change`, not an ad hoc approval/interview loop.

## Closure Check

- [ ] Trigger, root cause, and contributing factors are stated separately.
- [ ] Unknown root cause is admitted as unknown — never fabricated.
- [ ] Every follow-up has an owner.
- [ ] `resolved` includes `recovery: verified` and observed baseline/threshold/window evidence; unresolved symptoms or unrun checks cannot be waived by approval.
- [ ] UTF-8 artifacts validate independently of the process's stdin encoding; non-UTF-8 process configuration does not reject verified recovery or bypass unverified-recovery rejection.
- [ ] Unknown root cause remains `monitoring` with a symptom/baseline/threshold rule and owned investigation.
- [ ] Permanent fixes go to `operations`, `codebase-audit`, or concrete-code `debugging`/`test-driven-development` as appropriate.
