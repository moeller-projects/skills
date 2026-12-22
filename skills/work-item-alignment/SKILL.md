---
name: work-item-alignment
description: "Use when tracing work-item criteria to specs, tasks, code and checks or verifying scope changes. For fetching tickets use azure-devops."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Work Item Alignment
  version: "2.0.0"
  summary: Preserve authoritative work-item scope, bidirectional traceability, current source evidence, and honest per-criterion fulfillment.
  invocation: model
---

# Work Item Alignment

Trace each requirement to its source, implementation and observed checks. Record gaps alongside each criterion.

## Workflow

1. Read `references/alignment.md` before establishing or revising a work-item
   baseline, assessing requirement/acceptance-criterion coverage, or preparing
   publication or spec sync/archive. Apply its source-freshness, traceability,
   creator/delegated-owner, and caller-outcome rules.
2. Maintain one alignment record in the caller's existing authorized artifact or
   report. Return affected source IDs, actual deltas, evidence gaps, and required
   owner decisions; do not create an additional ledger or mutate source items.
3. Let the caller investigate missing facts and route genuine user decisions to
   its clarification primitive. This skill does not start interviews, authorize
   experiments/writes, or turn supplied intent into external owner authority.

## Output

Contribute the complete alignment table and source revision/freshness, reverse
scope mapping, acknowledgment state, and per-criterion evidence gaps to the
caller's report. Separate implementation present from behavior verified. Missing
source/evidence is unavailable, not a confirmed code defect or an empty baseline.

## References

- `references/alignment.md` — read for every work-item baseline, scope delta,
  fulfillment assessment, source refresh, publication, or sync/archive check.
