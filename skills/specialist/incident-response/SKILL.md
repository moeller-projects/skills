---
name: incident-response
description: "Use when production is down or degraded and needs triage, mitigation or rollback. For local failures use debugging."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Incident Response
  version: "4.2.0"
  summary: Respond to live production incidents with mitigation-first triage, disciplined timelines, clear comms, and durable follow-ups.
---

# Incident Response

## Purpose

Respond to live production incidents: stabilize first, capture a trustworthy timeline, keep communication factual, and convert every incident into durable follow-ups once the fire is out.

## Workflow

1. Declare impact, affected users, lead, channel and severity. Choose the higher severity when uncertain.
2. Mitigate before root-cause work. Attempt or explicitly rule out rollback, flags, failover or rate limits. Change one variable at a time. If no safe approved action exists, escalate. For a suspected breach, read `rules/suspected-breach.md` first, because a rollback or restart can destroy the evidence.
3. Log each action and observation in UTC with its actor. Mark reconstructed times as estimates. Give factual updates with impact, action and next update time.
4. Verify recovery against the baseline. Separate trigger, cause and contributing factors. Assign an owner to every follow-up.

## Severity Guide

| Severity | Meaning | Examples |
|---|---|---|
| SEV1 | Service down or data loss for all/most users | full outage, corrupted writes, breached data |
| SEV2 | Major feature down or degraded for a significant subset | checkout failing, elevated error rates |
| SEV3 | Minor degradation, workaround exists | slow dashboard, one region elevated latency |

## Output Contract

Default:

```text
status: investigating | mitigated | monitoring | resolved
severity: SEV1 | SEV2 | SEV3

impact:
- ...

timeline:
- HH:MMZ actor — action/observation

mitigation:
1. ...
- recovery: verified|unverified|unresolved — <on this line, give the observed metric, baseline/threshold and window, or exact gap>

root-cause:
- ...

follow-ups:
- ...

comms:
- ...
```

Update the incident record after each status change. Preserve evidence and partial outcomes. A resolved record requires `recovery: verified` with actual baseline/threshold/window evidence; unresolved or unrun recovery checks block resolution.

## Handoffs

- Hand off to `operations` for permanent infrastructure, deployment, or reliability fixes once the incident is stable.
- Hand off to `codebase-audit` for systemic code findings, or `debugging`/`test-driven-development` for a concrete permanent code fix once the fire is out.
- Hand off to `technical-writing` when the postmortem must become a durable document for a wider audience.
- Prioritize stabilization during live response without bypassing authority, rollback, security, or evidence checks.

## Error Handling

1. Local: If observability is unavailable, state the blind spot and retain user reports; use synthetic checks only within the applicable execution/access grants and label unrun checks.
2. Flow: If a mitigation worsens impact, prioritize its recorded rollback within the matching grant and record the result. If rollback is unauthorized or unsafe, stop new changes and escalate immediately.
3. Recovery: If root cause remains unknown, status MUST remain `monitoring`, include an explicit symptom/baseline/threshold monitoring rule, and assign an owned investigation follow-up — never fabricate a cause or declare `resolved`.

## Human-in-the-Loop

Before each production or destructive mitigation, verify approval for the target, blast radius, rollback and security controls. Before publishing, verify audience, channel and exact payload. Keep unresolved symptoms open regardless of approval.

## Assets

- `assets/templates/output.md` — read during response output formatting.
- `assets/examples/happy-path.md` — read during a normal incident from declaration through resolution.
- `assets/examples/edge-case.md` — read when observability is unavailable or the root cause is unknown.

## References

- `references/examples.md` — read when an incident ends in `monitoring` because the cause is unknown.

## Rules

- `rules/comms-discipline.md` — read when drafting or publishing an incident update.
- `rules/mitigate-first.md` — read when impact is ongoing.
- `rules/suspected-breach.md` — read when someone may have gained access, leaked data or tampered with a system.
- `rules/timeline-capture.md` — read when logging or reconstructing events.
- `rules/postmortem-handoff.md` — read during resolution and handoff.

## Tests

- `tests/validation-checklist.md` — use when reviewing incident closure or a postmortem.
