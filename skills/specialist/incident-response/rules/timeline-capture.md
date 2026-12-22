# Timeline Capture

`14:16Z on-call disabled checkout flag. 14:18Z error rate fell from 8% to 2% over two minutes.` Distinguish the action timestamp from the measurement window. Where timestamps disagree, preserve the sources and mark the estimated ordering.

## Checks

- Every entry carries a UTC timestamp, an actor, and an action or observation.
- Reconstructed entries are marked as estimates.
- Mitigations and their observed effects are both recorded.
