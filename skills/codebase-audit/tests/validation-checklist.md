# Codebase Audit — Validation Checklist

Run this checklist before accepting a code quality review as complete.

## Trigger Check

- [ ] Task is a whole-codebase/subsystem audit, not a PR/diff review (`pr-review`).
- [ ] Task is NOT exclusively documentation, test design, or infrastructure work.
- [ ] The audit did not silently apply patches or execute experiments; permission handling uses `workflow-authorization`.
- [ ] Remaining material behavior/scope decisions use `clarify-change`, not an ad hoc interview.

## Findings Check

- [ ] Findings are sorted by severity: critical → high → medium → low.
- [ ] Each finding includes a precise file:line location.
- [ ] Each finding states the issue, why it matters, and an exact actionable fix.
- [ ] A clean review uses an explicit `- none` finding marker.
- [ ] Performance concerns without profiling, benchmarks, or production metrics are evidence gaps, not severity-ranked defects.

## Patch Plan Check

- [ ] Required patch steps are listed in safe application order; a clean audit with no required action uses an explicit no-action marker.
- [ ] Each actual patch step identifies the file and action; performed checks are not invented future patch tasks.
- [ ] Performance changes are included only when profiling data exists.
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
