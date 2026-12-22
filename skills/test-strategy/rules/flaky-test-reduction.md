# Flaky Test Reduction

Capture the failing seed, execution order, time zone and shared fixture state. Compare an isolated run with a suite run, changing one variable at a time. If a temporary retry is necessary, record the original failure and the condition for removing the retry.

## Checks

- MUST identify the source of non-determinism before adding retries.
- Prefer deterministic fixtures, cleanup, and synchronization.
