---
name: verification-before-completion
description: "Use when about to claim work is complete, fixed, passing, or working, or before publication or a completion report. Require observed evidence for the exact reviewed state after its last relevant change; reuse applicable authorization rather than asking per check. Report precise gaps when execution is unauthorized or unavailable. Do not use for planning without a success claim or diagnosing an unknown failure."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Verification Before Completion
  version: "2.0.0"
  summary: Ground completion claims in applicable observed evidence, with automatic checks and honest unverified status when proof is unavailable.
  invocation: model
---

# Verification Before Completion

Own the general completion-evidence gate. Implementation, authorization,
publication, and work-item-specific traceability have separate owners.

## Workflow

1. Name the exact claim and the smallest check that proves it: relevant tests,
   build, linter, reproduction, read-back, or direct inspection for a genuinely
   inspectable criterion. A passing unrelated test does not prove the claim.
2. Use `workflow-authorization` to assess the actual operations, including
   implicit prerequisites. Reuse matching permission; do not ask again per task
   or skill transition. If authority or prerequisites are missing, report the
   exact gap instead of executing or claiming success.
3. Run the authorized check after the last relevant change on the exact reviewed
   state, then read the exit code and actual complete output. Existing observed
   evidence may be reused only when its revision, inputs/environment, and scope
   still apply; a new turn alone does not require rerunning it. Mutable source or
   external state still requires the domain's freshness/read-back checks.
4. Downgrade failed, partial, unavailable, stale, or unrun evidence. Approval may
   accept a disclosed risk, but it cannot turn missing proof into a passing run.
5. Report only the supported claim, with the evidence revision and remaining
   gaps. Keep actual operation state separate: a completed push/merge stays a
   recorded fact even if its verification is incomplete.

## Output contract

When standalone, return:

```text
status: verified|unverified|failed
claim: <the exact completion or success claim>
evidence:
- command: <check actually run>
  result: <exit code and observed output; reviewed revision/state>
gaps:
- <missing or inapplicable evidence, or none>
```

`verified` requires relevant observed evidence after the last relevant change.
When composed, contribute these evidence and gap fields to the caller's report;
do not replace its contract or emit a second full workflow report.

## Handoffs

- Use `workflow-authorization` before verification execution or any permission
  question; preserve independent operation limits already recorded by the caller.
- Hand off unknown causes of failed checks to `debugging` and coverage-design gaps
  to `test-strategy` within the active requested scope.
- Hand off work-item fulfillment and source-authority assessments to
  `work-item-alignment`; a generic green command cannot establish that alignment.
- Hand off commit/history planning to `git-planning` when requested.

## Scripts

- `scripts/dangling-refs.py --base <ref> [--worktree]` — use as read-only
  blast-radius inspection for renamed/removed definitions or signatures. Inspect
  remaining references rather than treating its regex result as complete proof.

## Validation checklist

- [ ] The claim and relevant reviewed state are explicit.
- [ ] Each executed operation had applicable authority.
- [ ] Evidence follows the last relevant change and covers the actual claim.
- [ ] Exit code and output were read; no partial or unrun check became passing.
- [ ] Operation state, implementation presence, and verification are distinct.
- [ ] The caller's report carries evidence and precise gaps without duplicate contracts.
