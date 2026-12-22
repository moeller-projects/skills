# Minimal Mutation

List the producer, consumers, configuration and tests that have to change together. Remove unrelated edits from the proposal. If the narrow patch breaks a caller or leaves a second write path unsafe, document the failing case that justifies widening the change.

## Checks

- Each suggested change MUST have a direct link to the stated problem.
- Broad rewrites MUST NOT be done unless the small path is clearly unsafe.
