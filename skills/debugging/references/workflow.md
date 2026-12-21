# Debugging Workflow

## 1. Capture and Reproduce

Record command, arguments, inputs, expected/observed results, exit code, working directory, versions, configuration, and state from available evidence. Accept supplied failures without demanding reruns. Use `workflow-authorization` before new reproductions; if no causal observation is available, label theories as hypotheses and name the missing experiment. Use `clarify-change` only for material user-owned expected behavior/target decisions.

## 2. Read and Rank Evidence

Read stack traces from the bottom (the initiating exception or causal frame) upward through wrappers and handlers. Treat the top-level error as a symptom until lower-level evidence supports causality. Rank hypotheses by direct observations, changed code, and experiment cost; label assumptions.

## 3. Isolate and Bisect

Change one variable at a time: input, environment, configuration, dependency, or code path. Use `git bisect` for a known-good/known-bad commit range; binary-search inputs or configuration when commits are not the axis. Record each result and keep the repro unchanged while narrowing.

## 4. Confirm, Fix, Verify

Require a falsifiable causal observation: removing the suspected cause prevents the failure, or reintroducing it recreates the failure. Attributable supplied experiment results count; static plausibility alone does not. Apply a supported fix only within requested scope, keep a regression check, and use matching execution grants for the original repro/nearby checks. Retain failing-before-passing evidence at identified revisions or report the exact unrun gap. Do not downgrade a confirmed cause merely because post-fix verification is unrun; do not call the fix verified either.

## 5. Stop and Escalate

Stop when the issue requires production-only intervention, privileged state, unavailable ownership, unsafe changes, or evidence that cannot distinguish hypotheses locally. Report what was attempted, the last known state, the evidence gap, impact, and the concrete owner/action needed.
