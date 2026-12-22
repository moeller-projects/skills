# Correctness First

For a mixed patch, separate the reproducible defect, its data or user impact and the minimum correction from optional cleanup. A formatting improvement cannot offset a data-loss path. Check behavior before and after each proposed change.

## Checks

- High-risk correctness issues MUST appear before readability suggestions.
- Proposed fixes MUST preserve intended behavior.
