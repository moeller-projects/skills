---
name: incident-response
description: Use when responding to a live production incident — triage, mitigation-first stabilization, timeline capture, comms, and postmortem follow-ups. Do not use when the task is planned deployment or rollback design (use `operations`), non-urgent code defects (use `codebase-audit`), or writing specs for permanent fixes before the incident is stable.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Incident Response
  version: "3.0.2"
  summary: Respond to live production incidents with mitigation-first triage, disciplined timelines, clear comms, and durable follow-ups.
---

# Incident Response

## Purpose

Respond to live production incidents: stabilize first, capture a trustworthy timeline, keep communication factual, and convert every incident into durable follow-ups once the fire is out.

## Workflow
1. MUST declare the incident: state severity (SEV1 / SEV2 / SEV3), current impact, and who is affected; if severity cannot be determined, declare the higher severity and downgrade later.
2. Mitigate before diagnosing: prioritize a safe rollback, feature flag, failover, or rate limit within the applicable production grant. Use `workflow-authorization` before execution; urgency is not authority. If no authorized safe mitigation exists, state the gap and escalate rather than experimenting in production.
3. MUST capture the timeline as events happen: UTC timestamp, actor, action, observation. Reconstructed timelines are marked as estimates.
4. MUST keep comms factual: what is impacted, what is being done, next update time. No speculation, no blame.
5. MUST identify root cause only after mitigation is verified; distinguish trigger, root cause, and contributing factors.
6. End with owned follow-ups and evidence-based status. Keep an incident investigating/monitoring while symptoms or required evidence remain unresolved; human approval cannot turn an unresolved incident into a resolved one.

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

During live response, update the incident record after each status change. Compose authorization, decisions, and verification evidence into this record rather than adding separate exact output blocks. Post-incident, report the actual supported status; do not force `resolved`. A resolved record requires `recovery: verified` with actual baseline/threshold/window evidence; unresolved or unrun recovery checks block resolution.

## Handoffs

- Use `workflow-authorization` for scoped production actions, destructive mitigations, and external communications; keep the execution gates below.
- Use `clarify-change` for material impact, target, or mitigation choices that evidence cannot settle; return promptly to the authorized response.
- Use `verification-before-completion` for mitigation/recovery claims and incorporate its evidence or gaps into the incident record.
- Hand off to `operations` for permanent infrastructure, deployment, or reliability fixes once the incident is stable.
- Hand off to `codebase-audit` for systemic code findings, or `debugging`/`test-driven-development` for a concrete permanent code fix once the fire is out.
- Hand off to `technical-writing` when the postmortem must become a durable document for a wider audience.
- Recommend `session-retro` for agent-environment lessons; initiation remains the human's choice.
- Prioritize stabilization during live response without bypassing authority, rollback, security, or evidence checks.

## Error Handling

1. Local: If observability is unavailable, state the blind spot and retain user reports; use synthetic checks only within the applicable execution/access grants and label unrun checks.
2. Flow: If a mitigation worsens impact, prioritize its recorded rollback within the matching grant and record the result. If rollback is unauthorized or unsafe, stop new changes and escalate immediately.
3. Recovery: If root cause remains unknown, status MUST remain `monitoring`, include an explicit symptom/baseline/threshold monitoring rule, and assign an owned investigation follow-up — never fabricate a cause or declare `resolved`.

## Human-in-the-Loop

Use `workflow-authorization` at execution time for:

- Each production change or destructive mitigation (data deletion, mass session revocation, draining a region), with the exact target, blast radius, and rollback/security review.
- Publishing external communications, with the exact audience/channel and payload. Drafting an update is not publishing it.

Reuse an applicable specific grant; request only missing authority. Resolution is an evidence gate, not an approvable exception: unresolved symptoms block `resolved` regardless of approval.

## Validation Checklist

- [ ] Severity declared with current impact.
- [ ] Mitigation precedes root-cause analysis on the timeline.
- [ ] Timeline entries carry UTC timestamps.
- [ ] No speculative root cause stated as fact.
- [ ] Every follow-up has an owner.
- [ ] Executed production/destructive mitigations and external communications had matching explicit grants.
- [ ] Recovery evidence supports the status; unresolved symptoms or unrun checks were not approved into success.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read during response output formatting.
- `assets/examples/happy-path.md` — read during a normal incident from declaration through resolution.
- `assets/examples/edge-case.md` — read when observability is unavailable or the root cause is unknown.
- `scripts/validate-output.py` — run with UTF-8 input when validating an incident artifact.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to validate skill output.
- `tests/validation-checklist.md` — read when checking incident response requirements.

## References

- `references/examples.md` — read for sample incident artifacts.

## Rules

- `rules/mitigate-first.md` — read during the mitigation phase.
- `rules/timeline-capture.md` — read while capturing the timeline.
- `rules/comms-discipline.md` — read during incident communications.
- `rules/postmortem-handoff.md` — read during resolution and handoff.
