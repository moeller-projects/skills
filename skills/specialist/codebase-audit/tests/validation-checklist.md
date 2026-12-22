# Codebase Audit — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger Check

- [ ] Task is a whole-codebase/subsystem audit, not a PR/diff review (`pr-review`).
- [ ] Task is NOT exclusively documentation, test design, or infrastructure work.
- [ ] The review stayed read-only unless a specific artifact or change was requested.

## Findings Check

- [ ] Findings are sorted by severity: critical → high → medium → low.
- [ ] Each finding includes a precise file:line location.
- [ ] Each finding states the issue, why it matters, and an exact actionable fix.
- [ ] A clean review uses an explicit `- none` finding marker.
- [ ] Speculative speed concerns are evidence gaps. A demonstrated failure at expected load belongs under correctness.

## Patch Plan Check

- [ ] Required patch steps are listed in safe application order; a clean audit with no required action uses an explicit no-action marker.
- [ ] Each actual patch step identifies the file and action; performed checks are not invented future patch tasks.
- [ ] Tuning recommendations cite profiling, benchmark or production measurements.
- [ ] Unrelated cleanup is deferred, not mixed into the patch.

## Risk Check

- [ ] Current evidence gaps and expected residual risks are listed without treating a proposed patch as verified.
- [ ] Critical-path changes include a verification step.

## Error Format

```text
error: <what went wrong during review>
gap: <what information was missing>
recovery: <action taken — e.g., skipped finding, asked clarifying question>
```
