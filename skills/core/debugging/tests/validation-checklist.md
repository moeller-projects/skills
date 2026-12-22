# Debugging — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger and Boundary Check

- [ ] The failure is local development work.
- [ ] Live production, standalone review, test-suite design, and PR review requests are handed off.

## Evidence Check

- [ ] Exact command, inputs, environment, state, expected behavior, and observed output are recorded.
- [ ] Supplied observations retain the command, state and revision needed to assess them.
- [ ] The innermost exception and throwing frame are distinguished from wrappers and symptoms.
- [ ] Hypotheses are ranked and variables isolated one at a time; static source/trace hypotheses name their missing experiment.
- [ ] Bisect or binary search is used when practical.

## Root Cause and Fix Check

- [ ] Root cause includes non-empty `finding` and `evidence`; confirmation requires a falsifiable experiment.
- [ ] Fix is narrow and does not claim unsupported behavior.
- [ ] The original reproduction was checked on the changed revision or its precise gap was recorded.
- [ ] Nearby behavior has results or a stated evidence gap.
- [ ] The regression check failed before the fix and passed afterward, or the limitation is documented.

## Output Mechanics

- [ ] `status` is exactly `reproduced`, `hypothesized`, `confirmed`, or `fixed`.
- [ ] Required fields are present and non-empty: `root_cause`, `repro_steps`, `fix`, `verification`, `regression_check`, `open_risks`.
- [ ] `root_cause` contains non-empty `evidence`.
- [ ] Open risks and escalation conditions are explicit; `fixed` never coexists with an unrun original repro.
- [ ] Supplementary unrun checks do not invalidate a passing original repro in the same item; supplementary success or stale passing evidence cannot hide an explicitly unrun original repro.
- [ ] When composed, evidence/status are folded into the caller's report, not another required exact block.

## Error Format

```text
error: <what prevented diagnosis or verification>
evidence-gap: <missing state, reproduction, source, or ownership>
recovery: <next experiment or escalation action>
```
