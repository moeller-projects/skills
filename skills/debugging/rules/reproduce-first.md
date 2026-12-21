# Rule: Reproduce First

> Impact: critical

## Description

Preserve a minimal deterministic failure or the supplied failure evidence before diagnosis. `workflow-authorization` governs any new reproduction; absence of execution authority permits a labeled hypothesis, not fabricated observations.

## Apply When

- Any local error, failing test, regression, or unexpected behavior is reported.

## Checks

- Record exact command, inputs, expected and observed output, exit status, environment, and state.
- Reuse attributable user-supplied failures without demanding a rerun; inspect source/trace context before requesting missing human decisions through `clarify-change`.
- Reduce unrelated setup in authorized reproductions while preserving the failure. For intermittent failures, record available observations and varying state; leave unrun experiments explicit.

## Anti-Pattern

Claiming a confirmed cause from a trace alone, executing an unauthorized repro, or rejecting supplied observations merely because the agent did not run them.
