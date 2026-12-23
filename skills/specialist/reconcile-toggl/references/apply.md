# Applying a proposal

An approval covers the rows and values of one shown proposal. Use its ID, never
the newest file. After context loss print it again with `load` and count only
approvals still visible in this task. If the record is missing or changed,
propose again.

## 1. Check protections

[Admins can edit locked time](https://support.toggl.com/lock-timesheets/), so a
successful write proves nothing. Check the old and the new day of each approved
row first.

| Protection | Look at | Clear if |
| --- | --- | --- |
| Lock date | workspace settings | Free or Starter plan, or the lock ends before these days |
| [Timesheet approval](https://engineering.toggl.com/docs/track/api/approvals/) | the user's timesheets | Free or Starter plan, approvals disabled, or nothing submitted or approved for these days |
| Invoicing | invoiced tags, external billing | the user says these days are not invoiced |

`GET /workspaces/{workspace_id}` shows the Premium plan as `business_ws` and
switched-off approvals as `disable_approvals`. It can also contain an `api_token`,
so extract only these fields. Stop on an HTTP error. A quota error says nothing
about protections.

If Toggl does not show a state, or the plan was downgraded recently, ask the user
about these days. An empty or forbidden response is no answer. Without a clear one
do not write, and never test a protection by writing. Pass protected entries and
days to `prepare` and `recheck`, even if the account could change them.

## 2. Prepare

1. Confirm `toggl-track` supports every required read and approved operation.
   If a capability is missing, report it and stop. Never drop unsupported steps
   to continue.
2. Read the range again as in [collection](collection.md#toggl), including the
   current timer. Run `prepare` with the review ID, fresh entries, exact approval
   and protected IDs and days. It excludes unapproved, protected, stale or
   conflicting changes and keeps groups together. Report every exclusion.
3. Require the timestamped backup before writing. It records the fresh entries,
   approval, skipped changes and write order. If `loses_time` names a day, show
   the loss and ask before proceeding. After any wait, refresh and prepare again.
4. Use the latest `--quota` counters for personal and organization requests
   separately. Budget every protection check, range page and timer read before
   each write, the writes themselves, and a final read even on failure. If a
   needed counter is unknown or insufficient, stop and report the gap. Recheck
   the budget after each response.

## 3. Write

- Start with `done: {}`. Before **each** operation, including inside a group,
  refresh the protections for the old and new days and all group members.
  Read the complete range and current timer again. Pass `review`, the exact
  `backup` path, fresh `entries`, fresh `protected` list and `done` to `recheck`.
  Include workspace and user IDs with every command.
- Only send the single returned `step` through `toggl-track`, immediately and
  exactly as approved. A null step ends the attempt. Never execute the list from
  `prepare` directly. No bulk edits or timers.
- Confirm the response against the endpoint contract, ID and requested fields.
  Record each confirmed row and service ID in `done`, e.g. `{"R2":9001}`.
  For a confirmed deletion use its original ID.
- On drift, a new protection, an unsupported step, an error or an unexpected
  answer, stop writing and verify. Mark a rejected request `failed` and an
  ambiguous outcome `uncertain`. Never replay a create or undo a step on your own.
  A concurrent edit can still occur between a read and a write.

A transfer adds coverage before removing it. An interruption can leave an
overlap. If no safe order exists, `prepare` skips the affected changes.

## 4. Verify

After success or interruption, read the range and timer again. Run `verify` with
the same review, backup, final entries, `done` and any `failed` and `uncertain`
row ID arrays. It compares with the approved changes, including skipped and
unfinished ones. Daily totals use timestamps. Report any `duration` discrepancy
even when the totals match. An unexpected entry with `looks_like` is a possible
lost create response. Investigate it before considering further action.

Report the backup path, confirmed writes, approved skips, unapproved changes,
failed, uncertain and remaining unattempted rows from `not_done`, expected and
actual totals, and every discrepancy. If read-back fails, report what remains
unverified. A deleted entry can only be recreated with a new ID.
