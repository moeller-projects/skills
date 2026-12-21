# Rule: Confirm and Regress

> Impact: critical

## Description

Require a falsifiable causal experiment before calling a root cause confirmed, then verify the original failure and encode the causal contract in a regression check.

## Apply When

- A likely cause has been identified and a fix is being considered or applied.

## Checks

- Test the suspected cause's prediction: remove it to prevent the failure, or reintroduce it to recreate the failure.
- The fix lands where the cause lives: sibling callers of the changed code are covered by the same fix or named in `open_risks`.
- Retain genuine pre-fix failure and post-fix passing evidence with source/revision, including attributable supplied results. Do not equate an approval with causal proof or an unrun check with passing.
- Use `workflow-authorization` for execution permissions and report incomplete evidence, residual risks, and escalation conditions in the caller's existing report.

## Anti-Pattern

Calling a correlated change the root cause, or declaring success from a new check without authorized evidence for the original failure.
