# Applying a reviewed proposal

## Bind approval to the preview

Run `review.py load` with integer `workspace`, `user` and the exact `review` ID
from the displayed proposal. Process the private output locally. Check the
saved organization, account, range, original entries, table and row payloads
against the user's grant. Never pick the newest file by default. A missing,
changed or mismatched record requires a new preview. Restore a matching record
after context loss, retaining only approvals verifiable in this task.

Check the method, target, request body and consequences of each approved row
through `toggl-track`. For cross-midnight edits require approval covering the
full effect. A backup cannot restore a deleted entry's ID. A changed proposal
needs fresh approval for the affected rows.

## Verify protections

Check date locks, [timesheet approvals](https://engineering.toggl.com/docs/track/api/approvals/)
and invoicing separately for the entry and source/destination periods. Use
authoritative workspace and plan evidence and the user's confirmed billing
conventions. Check for external billing and [invoiced tags](https://support.toggl.com/en-us/article/data-structure-in-toggl-track-14d14io/).
Apply one of these outcomes per protection.

- **Protected.** Skip the entry and dependent changes. Privileged edit access
  never overrides protection.
- **Clear.** Record the supporting read and period.
- **Not available on this plan.** Record affirmative evidence that this
  protection cannot apply for the period. Check historical protections and
  external billing separately. A current plan downgrade cannot clear either.
- **Unknown.** Stop before writes. An absent field, forbidden endpoint, empty
  response or lack of a particular tag alone proves nothing. Never test a
  protection by writing.

## Prepare locally

1. Re-read the complete range through `toggl-track` with the same boundary
   handling and record shape as Phase 1. Resolve any carry-in or missing data
   first. Keep new, unapproved and unchanged records in all checks.
2. Run `review.py prepare` with the verified `workspace`, `user`, `review`, fresh
   `entries` and an `approval` object reflecting only the user's exact grant.
   Use `{"all":true}`, `{"days":["2026-03-30"]}` or
   `{"rows":["2026-03-30/R1"]}`. Only `"deletes":["2026-03-30/R2"]` selects
   a specifically approved deletion. Include every affected Berlin day for
   a day-based approval. Exclude protected rows and their groups
   by expanding broader grants to eligible row IDs first. A midpoint repair
   requires both rows of its `overlap` group, just as a split needs every member.
3. Inspect `skipped`, `order` and `backup`. The helper compares existing records
   by ID and full content, defers partial, stale or conflicting split/overlap
   groups and saves the fresh range to a new `toggl-backup-<timestamp>.json` before
   returning candidate changes. Verify the path, scope and record count.
   An absent or failed backup forbids writes. Never reuse an earlier backup
   for a new attempt.
4. Overlay the eligible operations on the fresh range. Run the day checker on
   the final schedule. Check for duplicates, conflicts, lost time and unmet
   dependencies. Skip affected groups and report the reason. The local helper
   cannot verify service protections, user consent or completeness of a fetch.

## Write through toggl-track and verify

- Immediately before **each** operation re-read its target using
  `GET /me/time_entries/{id}` for existing entries. Compare with Phase 1,
  including the update marker. Recheck protections, and for moves and creates
  refresh affected intervals and check for collisions or existing results.
  Skip drift and affected dependents. A failed read is an error.
- Follow the reviewed order, one entry at a time. Preserve unrelated writable
  fields. Use only approved payloads. Never bulk patch or start a timer.
  Verify each response ID and resulting fields before continuing.
- For a split, require approval for every member and disclose the sequence
  before approval. Create and verify each new piece **before** shortening
  the original. Allow only the temporary overlap with that exact unchanged
  source within the approved split. If unsupported, defer the whole split.
  Recheck the source before shortening. On interruption preserve the source
  and report any verified new IDs, temporary overlaps and uncertain effects.
- For a midpoint overlap repair, approve both updates together and recheck both
  source records and the affected interval before starting. The helper orders
  the earlier entry's stop change before the later entry's start change. These
  are separate service writes, not an atomic transaction. If the second target
  drifts or an operation fails, stop and report any completed boundary change
  and remaining overlap; do not silently finish or undo the pair.
- Stop writes at the first error or unexpected result. Never replay a create
  or roll back automatically. Reconcile uncertain outcomes by ID and interval.
- After success or interruption, re-read the complete range when permitted.
  Compare against Phase 1 plus only the approved rows, including skipped
  approved rows. Verify creates by returned ID and fields, updates by ID
  and preserved fields, and deletes by confirmed absence. Check untouched
  records too. Report the backup path, confirmed, skipped, failed, uncertain
  and unattempted rows, actual versus approved daily totals and every
  discrepancy. If read-back fails, identify the unverified scope.
