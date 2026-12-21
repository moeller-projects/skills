# Operations — Output Template

## Default (risk + plan + checks + rollback + security)

```text
risk:
- <risk description> — <likelihood: low|medium|high> / <impact: low|medium|high|critical>

plan:
1. <step> — <responsible party or tool>; <production/destructive execution gate or matching grant/source>
2. <step> — <responsible party or tool>; <execution gate if applicable>

checks:
- [ ] <pre-condition or post-condition to verify>

rollback:
- <step to undo the change if it fails>
- artifact: <what to preserve before executing>

security:
- <security concern or mitigation>
```

## Minimal (single-step change, same sections)

```text
risk:
- <risk description> — <likelihood> / <impact>

plan:
1. <single change step> — <responsible party or tool>

checks:
- [ ] <one verification step>

rollback:
- <one rollback step>
- artifact: <what to preserve first>

security:
- <security concern or explicit "none identified">
```

## Rules

- List risks before the plan; do not bury them at the end.
- Every destructive or irreversible step must have a rollback entry.
- Record production/destructive/irreversible execution gates per the entrypoint. `workflow-authorization` reuses matching grants; drafting a plan/verdict requires no deployment approval and executes nothing.
- Every check must be a concrete, executable command or observable state.
