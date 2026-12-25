# Work-item alignment

Use this discipline when checking a work item's requirements and acceptance
criteria against a proposed spec/OpenSpec change or its implementation. Keep the
source requirements authoritative: a spec, green task checklist, or passing
OpenSpec syntax check cannot prove the work item was implemented correctly.

## Contents

- [Establish the baseline](#establish-the-baseline)
- [Check source freshness](#check-source-freshness)
- [Trace in both directions](#trace-in-both-directions)
- [Make scope changes visible to the creator](#make-scope-changes-visible-to-the-creator)
- [Assess evidence honestly](#assess-evidence-honestly)
- [Caller outcomes](#caller-outcomes)

## Establish the baseline

- Read the full work-item description and acceptance criteria, not just its title,
  PR-linked summary, or generated spec. Preserve the source ID, revision or fetch
  timestamp, and exact requirement meaning. Give each requirement and criterion
  a stable local ID when the source has none, such as `456-R1` and `456-AC1`.
- A linked item, such as the parent, can set a limit that also binds this one. List
  that limit in the table under the linked item's ID, for example `400-R1`, with its
  revision. Leave out what the linked item asks of other work.
- Record missing or ambiguous source data as unavailable, not an empty set of
  requirements. Do not silently drop nonfunctional constraints, permissions,
  failure behavior, or negative acceptance cases.
- If a sentence can be read in more than one way, look for evidence first and then
  ask the user. Their reading decides. Record it as the user's reading, with the
  reading it rules out. It never counts as an acknowledgment by the owner. If the
  user can't settle it, it stays an open question for the owner. A reading can't drop
  or change what the item says. That still needs the owner.
- An acceptance criterion is any sentence in the item that states a result someone
  can check. It can stand in the description, a criteria field, a custom field or a
  bug's expected result. "Support agents must not see the export button" is one,
  "improve the export" isn't. A sentence that is a requirement and a criterion gets
  one row. One that appears only in a comment doesn't count, because anyone can
  write it. Ask the user about it.
- If the complete item states no requirement or no result that can be checked,
  planning stops until its owner adds it. Suggested wording is never a baseline. A
  review of existing code reports the gap and judges by what the item does state.
- Identify the work-item creator or an explicitly delegated requirements owner
  for scope decisions. Do not assume the operator, assignee, reviewer, or PR
  creator holds that authority. Normalized work-item handoffs may omit creator
  identity; obtain read-only source metadata or ask for confirmation rather than
  inventing a field or inferring identity from a display name.

## Check source freshness

Before a final fulfillment claim, publication, or spec sync/archive mutation,
refresh the work item, and every linked item the table cites, through the existing
GET-only source flow and compare its current requirements, acceptance criteria, and scope-relevant constraints or
decisions with the approved baseline. Do not rely solely on the initial handoff,
code HEAD, or passing checks. Record the observed source revision (when available),
retrieval time, and comparison result in the existing alignment record/ledger.

- If the requirements are unchanged, continue without another approval round.
  A revision change caused only by unrelated metadata or comments does not
  invalidate approved scope or applicable implementation evidence.
- If requirements differ, preserve both snapshots and show the actual delta.
  Block dependent publication, mutation, and fulfillment claims until the affected
  scope/spec/plan decisions, creator acknowledgments, and verification evidence
  are reconciled. Reopen only affected approvals; never silently replace the
  baseline or reinterpret code to fit the new text.
- If refresh fails or is partial, report source freshness as unavailable and block
  publication, sync/archive mutation, and claims that current requirements are
  met. Do not substitute cached requirements as fresh evidence.

For an explicitly requested snapshot-only, read-only review, no live refresh is
required: identify the pinned source revision or snapshot timestamp and qualify
all coverage claims against it. State that current-source freshness was not
checked; this exception does not authorize publication or mutation.

## Trace in both directions

Maintain one alignment table in the caller's report or existing ledger. Do not
create a new file without permission. Include every source requirement and
acceptance criterion; a representative sample is insufficient.

| Source ID and expected behavior | Spec/OpenSpec clause | Task or changed code path | Check and observed result at revision | Assessment / gap |
| --- | --- | --- | --- | --- |
| 456-AC1: support agents cannot export | export/spec.md, access rule | export handler, permission branch | negative-role test; not run — <reason> | implementation present; behavior unverified |

Before implementation, code/check columns may be planned, clearly labeled as
such. Mark genuinely inapplicable artifact columns with a reason; do not create a
spec solely to fill the table. A missing required artifact is a gap, not "not
applicable." Before completion or review, replace plans with actual paths, line ranges,
reviewed commit/revision, and evidence. Trace the implementation path, including
relevant callers, permissions, persistence, and errors; a matching test name or
keyword is not proof of correct behavior.

Also trace every changed spec/OpenSpec requirement, scenario, design decision,
and task back to a source ID or an explicitly acknowledged scope decision.
Include new files, removals, weakened wording, capability deltas, and sync/archive
changes; do not inspect only application code. Necessary supporting technical
changes may map to a requirement with a concrete rationale. Unrelated features,
refactors, or altered business rules are not supporting work merely because the
agent thinks they improve the design. Preserve unrelated existing content.

## Make scope changes visible to the creator

Before adding unrelated scope or changing/removing a source requirement:

1. Show the exact proposed delta, affected source IDs and artifacts, rationale,
   behavioral consequences, and current-change versus separate-follow-up choice.
2. Obtain and record the creator's or explicitly delegated owner's acknowledgment
   of that specific delta, plus the workflow's scope/write approvals. The current
   user can supply this acknowledgment only when their authority is established,
   or provide attributable evidence from the owner. Silence, a generic "go ahead,"
   or unrelated PR approval is not acknowledgment of an undisclosed change.
3. Reconcile the approved baseline and affected spec, tasks, checks, and approvals
   before dependent implementation. Keep the original source and decision trail;
   do not silently rewrite the work item or retrofit the spec to excuse code.

Absent this evidence, keep additions as proposals or separate follow-ups. An
existing approved spec does not override conflicting work-item requirements by
itself. A clarification interview may resolve options but cannot bypass this
owner-awareness gate. Do not contact owners or write to Azure DevOps without
separate permission.

## Assess evidence honestly

- Separate **implementation present** from **behavior verified** in every row.
  Runnable behavior needs observed checks covering the expected result and
  relevant negative/boundary cases at the reviewed revision. A check must assert
  the intended behavior; a passing but irrelevant test is insufficient. For a
  directly inspectable criterion, state the specific inspection evidence.
- Assess the checks and permissions supplied by the caller; do not authorize or
  run new checks from this evidence primitive. Unrun, unavailable, stale, or
  incomplete results leave the relevant behavior unverified, never passing.
- Use the caller's `met|partial|unmet|unavailable` coverage vocabulary where
  available: `met` requires evidence for the entire criterion; `unmet` means a
  confirmed contradiction or missing required behavior; `partial` means only
  part is supported; `unavailable` means the needed source or evidence is absent.
  An overall value is the worst of its rows, in the order `unmet`, `partial`,
  `unavailable`, `met`. Overall `met` also requires that no scope delta is
  unacknowledged. A row that the owner agreed to defer is `deferred`, with the
  source, and doesn't count for the overall value.
  Missing evidence is not itself proof of a defect.
- Recheck the table and reverse scope mapping after new requirements, code/spec
  changes, final review fixes, or OpenSpec sync/archive diffs. Invalidate affected
  evidence and approvals; preserve unchanged rows only while their evidence
  remains applicable. Never claim all requirements met from an earlier revision.

## Caller outcomes

- **Implementation:** unresolved requirements, confirmed missing/incorrect
  implementation, or unacknowledged scope changes block dependent work and
  publication. Unrun behavior checks remain an explicit gap; a separately approved
  draft with such gaps is not acceptance or proof of correctness and does not
  bypass the source-freshness gate.
- **Read-only review:** report confirmed requirement/spec/code mismatches as
  findings through the review method, with source IDs and changed-line evidence.
  Distinguish an unacknowledged delta from unavailable acknowledgment evidence;
  do not assert the creator was unaware without evidence. If source or
  verification evidence prevents assessing fulfillment, do not claim clean or
  all-met; request clarification/evidence. Never edit artifacts to make a review
  pass, suppress an unrelated confirmed defect, or downgrade its severity.
