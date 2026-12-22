# Ticket-focused entries

## Identify and label the ticket

Start the description with an explicit namespace whenever a verified ticket is
available: `#12684 Consultant order comments` for an Azure work item, or
`FD#4377 Pickup inbox failure` for Freshdesk. Keep a useful short subject.

Use `review.py ids` with `source: "toggl"` for Azure candidates. For Freshdesk
use `{"source":"toggl","system":"freshdesk","text":"FD#4377 Pickup inbox failure"}`.
The default system is `ado`; results from the two systems must never be merged
as bare integers. Exclude PR mentions such as `PR #9560` from work-item IDs.
Freshdesk IDs may currently have four digits, but Azure work items can too:
namespace comes from explicit references and verified source links, not length.
Do not truncate an explicit ID when its system grows beyond four digits.

An existing leading bare number, such as `12684 Consultant order comments`, is
a candidate reference rather than missing evidence of all work. Resolve its
system and existence, retain the original label as provenance, and propose a
prefix-only normalization when corroborated. Do not silently change its ticket
or duration. A matching title alone cannot assign an unlabelled block.

An exact incident identifier in a time description, such as an order reference,
can corroborate a ticket when a fetched ticket field names the same identifier
and issue context. Record the field, dated source and match; preserve conflicting
matches and leave ambiguous cases pending. This can support a proposed label,
not extra hours or a duration split. Do not equate unrelated incidents merely
because they affect the same customer or happen near each other.

Freshdesk references may be corroborated by an explicit reference in a fetched
work item or by authorized Freshdesk data. State which source was actually
checked; an Azure reference is not a read of the Freshdesk ticket. If no verified
identity is available, retain the specific description in Unassigned. Preserve
manual meetings without inventing a ticket for them.

## Project, task and billing choices

A user-confirmed **no project** choice is intentional, not missing information
to fill automatically. Clear the project-linked task when clearing its project;
`review.py` rejects a proposed task without a project. Do not infer a billing
change from removing a project. Keep the existing flag unless a separate billing
choice is confirmed.

Historical mappings are candidates, not universal policy. Check the actual
project and available tasks before offering choices. Explicit user classification
supersedes earlier assumptions: work on one's own PR can be Code Review even
when the commits contain code changes. A task ID belongs to its project; a task
with the same name elsewhere is a different target. Show each split portion's
reviewed project, task and billing fields rather than blindly copying the source.

## Keep a single ID in each entry

Follow the equal-split rule in Phase 4 for blocks with confirmed ticket
membership. For example, an approved 09:00–10:00 block covering two verified
IDs becomes 09:00–09:30 for the first and 09:30–10:00 for the second. A 101-second
block becomes 50 + 51 seconds, not two rounded minutes. Both pieces retain the
source's project, task, tags and billing fields unless separate changes are
supported and reviewed.

Do not put `#12716 FD#4377` into one entry. When both IDs are confirmed for a
block, keep both as separate portions even if they refer to one case. Partition
the same block; do not duplicate its duration or claim two independent work
efforts. Do not drop a confirmed ID merely to avoid a split, or add another ID
solely because a cross-link exists. The convention is not proof that an
unassigned interval belongs to either ticket.

Use one update for the retained source portion and creates for its other
portions, all sharing a split group. An unresolved existing overlap makes the
affected interval split pending. Show the complete group and its temporary
apply-time overlap risk; follow the existing apply procedure only after exact
approval. Do not round away seconds or replace an approved allocation merely
for nicer totals.

## User-confirmed midpoint overlap repairs

This is not a source-block split. Removing duplicated overlap reduces logged
time while preserving unique covered time. Show both totals and the exact delta,
and obtain the user's choice of timing convention before proposing the repair.
Equal allocation of parallel ticket work does not by itself settle clock errors.

For two crossing intervals `A.start < B.start < A.stop < B.stop`, set both inner
boundaries to `B.start + floor(overlap_seconds / 2)` after that convention is
confirmed. Preserve the two outer boundaries. An odd overlapping second stays
with the later portion. Defer nested, third-party, running or subsecond-overlap
cases rather than guessing; keep all affected days within the reviewed range.

Mark both update rows with one nonempty `overlap` ID, using review helper
version 2.3.0 or later rather than an older installed copy. The helper validates
the shared midpoint and unchanged outer boundaries. It defers a partially approved,
stale or newly conflicting pair as a unit. One row cannot also be a `split`
member. Do not use the source-partition validator for these two existing entries.
Apply-time coordination is not an atomic service transaction; follow the apply
procedure for order, rechecks and interruption reporting.

## Recommend a usable draft

Keep alternatives ticket-focused as well: vary only supported ticket allocations,
not the level of aggregation into client, project or activity buckets. Preserve
tracked blocks where allocation is unknown and name the pending choice. Missing
ADO activity can mean meetings, research or other work; never delete such time.
Formatting a verified existing ID is independent of claiming that day's work
was human-authored or changing its duration. Keep confidence and provenance
separate for identity, timing and attribution.
