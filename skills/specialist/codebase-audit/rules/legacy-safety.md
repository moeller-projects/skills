# Legacy Safety

Map persisted formats, implicit defaults, consumers and scheduled jobs. Capture current behavior at a public boundary before replacing it. Separate compatibility work from removal and name the evidence that makes rollback safe.

## Checks

- MUST identify coupling or hidden dependencies that raise migration risk.
- MUST break modernization into safe, reviewable steps.
