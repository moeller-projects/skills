# Rule: Deployment Safety

> Impact: critical

## Description

Prioritize safe rollout, blast-radius control, health verification, and operator visibility before endorsing a deployment path.

## Apply When

- A release, migration, or infrastructure change is involved.

## Checks

- The plan MUST include staging, gating, or progressive rollout where appropriate.
- Health checks and failure signals MUST be defined.
- Draft/review the safety plan without executing it; `workflow-authorization` handles grants at execution, including the entrypoint's production/destructive step gates. No approval substitutes for missing safety evidence.

## Anti-Pattern

Treating deployment as a single irreversible step with no guardrails.
