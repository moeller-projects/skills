# Codebase Audit — Output Template

## Default (findings + patch plan + risk)

```text
findings:
- [critical|high|medium|low] <file>:<line> — <issue>
  why: <why this matters>
  fix: <exact change to make>

patch-plan:
1. <first change — file and action>
2. <second change — file and action>

risk:
- <current evidence gaps and expected residual risk if the patch is applied>
```

## Clean review (same contract)

```text
findings:
- none

patch-plan:
- none

risk:
- <inspection limits and residual risk, or none>
```

No required correction means no artificial patch steps. Never invent a severity-ranked performance defect without measurements.

## Rules

- Sort findings by severity: critical → high → medium → low.
- Every finding requires location, issue, why, and fix.
- List required patch steps in safe application order; use an explicit no-action marker when none are needed.
- State residual risk explicitly, including `none`.
