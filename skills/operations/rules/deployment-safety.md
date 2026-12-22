# Rule: Deployment Safety

> Impact: critical

## Description

Prioritize safe rollout, blast-radius control, health verification, and operator visibility before endorsing a deployment path.

## Apply When

- A release, migration, or infrastructure change is involved.

## Checks

- Stage behavioral changes before production. Define entry and exit criteria, progressive rollout steps where applicable and the conditions for halting or reversing the rollout.
- Health checks and failure signals MUST be defined.
- Keep planning separate from execution. Approval cannot replace missing health or rollback evidence. Record the responsible operator and exact production target for each step.

## Anti-Pattern

Treating deployment as a single irreversible step with no guardrails.
