# Test Strategy — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger Check

- [ ] Task involves planning/reviewing coverage or test quality; test writing/behavior implementation goes to `test-driven-development`.

## Test Plan Check

- [ ] Test levels chosen are the lowest cost that prove the behavior.
- [ ] Happy-path cases are present.
- [ ] Failure and edge-case cases are present.
- [ ] E2E tests are noted as deferred if the environment is unavailable.

## Cases Check

- [ ] Every case is a test case translated from the acceptance criteria; any chosen format is applied consistently.
- [ ] Every case has a type (unit, integration, e2e) and priority.
- [ ] Every case is independently runnable without shared mutable state.

## Coverage Gaps Check

- [ ] Every uncovered behavior is listed in `coverage-gaps`. An explicit `none` is valid when coverage is complete.
- [ ] Deferred tests have a clear re-enable condition.

## Risk Check

- [ ] Remaining coverage risk is stated after the plan.
- [ ] Gaps that block a release are clearly distinguished from optional coverage.
- [ ] Planned cases remain distinct from implemented cases and observed passes.
- [ ] Work-item criterion/source IDs and unverified evidence gaps use `work-item-alignment` within the caller's existing report.

## Error Format

```text
error: <what went wrong during test design>
gap: <behavior that could not be tested>
recovery: <action taken — e.g., deferred E2E test, noted coverage gap>
```
