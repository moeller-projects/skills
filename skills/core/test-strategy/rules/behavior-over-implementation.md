# Behavior Over Implementation

Try replacing the private algorithm while preserving every observable result. A test that would fail solely because a helper was renamed checks the wrong boundary. For a required outbound message, assert the public payload and destination.

## Checks

- Assertions MUST focus on outputs, state changes, or user-visible results.
- MUST NOT mock or assert internals unless they are the contract.
