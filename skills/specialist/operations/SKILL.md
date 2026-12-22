---
name: operations
description: "Use when planning CI/CD, Kubernetes deployments, rollback, resilience or threat models. For an active outage use incident-response."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Operations
  version: "3.1.0"
  summary: Plan safer delivery across CI/CD, containers, Kubernetes, reliability, threat modeling, and rollback decisions.
---

# Operations

## Purpose

Handle DevOps, CI/CD, containers, Kubernetes, reliability, threat modeling, deployment safety, and operational risk with explicit safeguards.

## Workflow

1. Establish the system boundary, target environment, change and operational risk. Rank security, delivery and runtime failures by likelihood and impact.
2. Check reproducibility, least privilege and observability. Stage behavior changes before production. Name the responsible operator or tool, preconditions, health checks and stop conditions.
3. Include a recovery check and rollback for every destructive step. Preserve the exact artifact, cluster/context, namespace and environment before acting.
4. Mark the plan `BLOCKED` or `ABORT` if safeguards are missing or an unacceptable risk lacks mitigation. Give only unblock conditions. Pending approval alone may remain an execution gate in a safe draft.

## Output Contract

Default:

```text
risk:
- ...

plan:
1. ...

checks:
- ...

rollback:
- ...

security:
- ...
```

## Handoffs

- Accepts work from `codebase-onboarding` once the operational or deployment surface is identified.
- Accepts work from `spec-writing` when an approved spec includes infrastructure or deployment requirements.
- Return the operational plan/evidence to the caller; perform internal safety and evidence reviews without another human approval round.

## Error Handling

Reconcile remote state before retrying uncertain operations. Keep recovery artifacts intact. With no safe approved rollback, stop new changes and escalate with the proposed recovery steps.

## Human-in-the-Loop

Review and drafting are read-only. Verify step-specific approval before production deployment, migration, deletion, overwrite, drain, scale to zero or irreversible rollback. Include target, consequences and recovery path. Approval cannot waive failed safety checks.

## Assets

- `assets/templates/output.md` — read when formatting the operational plan.
- `assets/examples/happy-path.md` — read for a Kubernetes liveness-probe scenario.
- `assets/examples/edge-case.md` — read when an unacceptable risk must abort the plan.

## Rules

- `rules/ci-cd-reproducibility.md` — read when building or reviewing a pipeline.
- `rules/deployment-safety.md` — read when planning a production rollout or migration.
- `rules/kubernetes-safety.md` — read when a workload runs on Kubernetes.
- `rules/resilience-rollback.md` — read when changes affect availability or data integrity.
- `rules/threat-model-boundaries.md` — read when assessing security exposure or abuse cases.

## Tests

- `tests/validation-checklist.md` — use when reviewing a rollout for execution readiness.
