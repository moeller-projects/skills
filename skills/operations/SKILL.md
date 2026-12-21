---
name: operations
description: Use when planning or reviewing CI/CD, infrastructure, containers, Kubernetes, rollout safety, or operational risk. Do not use when the task is pure application refactoring or documentation-only work, or when reviewing application/library security (use `codebase-audit`; operations covers infrastructure, deployment, and cluster security).
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Operations
  version: "2.0.1"
  summary: Plan safer delivery across CI/CD, containers, Kubernetes, reliability, threat modeling, and rollback decisions.
---

# Operations

## Purpose

Handle DevOps, CI/CD, containers, Kubernetes, reliability, threat modeling, deployment safety, and operational risk with explicit safeguards.

## Workflow
1. Define the system boundary, target environment, change surface, and operational risk from evidence; use `clarify-change` for material target or risk-tolerance decisions still unresolved.
2. MUST identify delivery, security, and runtime failure modes.
3. MUST design the safest plan for build, release, runtime, and rollback.
4. MUST verify reproducibility, least privilege, and observability needs.
5. Deliver the plan with checks, rollback, security notes, and step-specific execution gates. Drafting or reviewing a plan does not require deployment approval and does not execute its commands; record existing grants or still-required approval on the affected steps.
6. Stop dependent execution with an explicit `BLOCKED`/`ABORT` representation when safety prerequisites are absent; list only unblock conditions, not executable deployment steps. Missing execution permission alone may remain a gate in an otherwise safe draft.
7. MUST preserve the production artifact before destructive work and tie rollback to its exact namespace, cluster/context, and environment. Rollback MUST include a recovery check.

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

- Use `workflow-authorization` for scoped edits, execution grants, and permission reuse; the production/destructive gates below remain mandatory.
- Use `clarify-change` for remaining material operational decisions, then return to the authorized caller.
- Accepts work from `codebase-onboarding` once the operational or deployment surface is identified.
- Accepts work from `spec-writing` when an approved spec includes infrastructure or deployment requirements.
- Return the operational plan/evidence to the caller; perform internal safety and evidence reviews without another human approval round.

## Error Handling

1. Local: If an authorized check fails, inspect the result and retry only when safe within its grant; reconcile uncertain remote outcomes before retrying.
2. Flow: Abort the plan if threat model surfaces an unacceptable risk without a mitigation path.
3. Recovery: Preserve rollback artifacts before destructive work. Execute rollback only within the applicable step-specific grant; if absent, hold changes and escalate with the exact recovery plan.

## Human-in-the-Loop

At execution time, each affected step needs a matching explicit human grant recorded through `workflow-authorization`:
- Production deployment or migration, with its exact target and consequences.
- Destructive operations (delete, overwrite, drain, scale to zero), each with its own blast radius and recovery path.
- Irreversible rollback, with the artifact and recovery context preserved.

Reuse an already-applicable specific grant; another step's approval is not a substitute. Neither approval nor a draft verdict can make failed safeguards or unrun checks pass.

## Validation Checklist

- [ ] Risks listed before the plan with likelihood and impact.
- [ ] Every destructive step has a rollback entry with artifact.
- [ ] Execution gates are attached to production/destructive steps; planning was not blocked merely to obtain execution approval.
- [ ] Unacceptable risk without mitigation aborts the plan.
- [ ] Every check is a concrete, executable command.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read when formatting the operational plan.
- `assets/examples/happy-path.md` — read for a Kubernetes liveness-probe scenario.
- `assets/examples/edge-case.md` — read when an unacceptable risk must abort the plan.
- `scripts/validate-output.py` — run when validating an operational plan.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to validate skill output.
- `tests/validation-checklist.md` — read when checking the skill's validation requirements.

## References

- `references/examples.md` — read for sample operational plans.

## Rules

- `rules/deployment-safety.md` — read when planning deployment safeguards.
- `rules/ci-cd-reproducibility.md` — read when reviewing reproducibility.
- `rules/kubernetes-safety.md` — read when changing Kubernetes resources.
- `rules/threat-model-boundaries.md` — read when defining security boundaries.
- `rules/resilience-rollback.md` — read when planning resilience or rollback.
