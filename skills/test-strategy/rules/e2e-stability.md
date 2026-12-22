# E2E Stability

Use a unique fixture per case, locate controls by stable accessible name and wait for an observable result. For a save, verify persisted state after a reload. Each case must work in isolation and in a different order.

## Checks

- Prefer user-facing, stable selectors and deterministic setup.
- MUST remove timing assumptions and shared mutable state.
