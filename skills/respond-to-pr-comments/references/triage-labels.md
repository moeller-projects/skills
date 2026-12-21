# Triage Labels

## Labels and verdict mapping

| Label | Meaning | `review-response` verdict | Planned action |
|---|---|---|---|
| `fix-recommended` | An in-scope fix is still needed. | `fix-recommended` | Record the plan. Apply only within authorized scope, then update the label and verdict. |
| `accept` | This run applied a fix or published a verified pre-existing local fix. | `accepted` | Describe the fix and cite its commit in the reply. |
| `push-back` | Reasoned disagreement. | `declined` | Explain the technical reason and invite discussion. |
| `unclear` | The request is ambiguous or decisive evidence is unavailable. | `clarification-needed` | Investigate and record the gap. Use `clarify-change` for a user decision or draft a separately authorized question when the reviewer can resolve it. |
| `answer` | Reviewer asked a question and no code change is needed. | `answered` | Answer with code or documentation evidence. |
| `already-fixed` | The PR already contained the verified fix at triage. | `accepted` | Cite the verified commit without claiming a new change. |
| `out-of-scope` | Valid feedback belongs outside this PR. | `declined` | Explain the scope boundary and propose a follow-up; creating it needs its own grant. |
| `awaiting-reviewer` | The last speaker is the PR author. | none | Skip and report the thread. |

## Verify existing fixes

Read the current tip of `pull_request.source_branch` from the PR's verified source repository, including the fork when applicable. Record the tip in the evidence. Local HEAD, cached tracking refs and matching branch names alone cannot establish what the PR contains.

- A fix is verified on the PR only if the cited commit is the tip or an ancestor of it and the code at that tip still addresses the finding. A later revert can undo a reachable fix.
- If an in-scope defect remains at the tip, use `fix-recommended` with `commit: none`. Record any existing local fix separately by thread and SHA to avoid duplicating it.
- If the source or history cannot be verified and the outcome remains uncertain, use `unclear` with `commit: none`. Record the missing evidence and continue independent threads.

## Publish a reused local fix

1. Only preview a reused fix for publication in a full run when its commit is in the reviewed outgoing range and the fix remains effective at the proposed HEAD. Keep the current verdict open. For the combined preview and dry-run, draft the exact `accept` reply citing that SHA and mark its publication conditional on the push and read-back. Keep the condition outside the reply body.
2. After a successful push and matching read-back, apply “Verify existing fixes” to each reused commit. For each verified fix, record `accept`, `accepted`, the reused SHA, evidence and test status before posting or reporting, even if the reply was declined. Clear the resolved risk and retain any verification gaps. Reuse approval for the unchanged reply.
3. If the push is declined, fails or cannot be confirmed, or the fix fails verification, block the dependent reply. Keep the status supported by the remote evidence. Never substitute a pending reply without its own approval.

## Thread state rules

- Sort comments by `comment_id` and inspect the full conversation.
- Identify the PR author by matching `author_id` to `pull_request.created_by.id`; display names are not reliable identity keys.
- If either stable identity is absent, inspect available metadata; otherwise leave the speaker unknown and thread unclassified. Use `clarify-change` only when unavailable user-owned context must be supplied.
- Before routine skipping, reserve explicitly selected status-only recovery thread IDs. Refresh them, verify any claimed prior reply by stable comment/author ID and content against fresh ADO data, and route eligible ones to status-only preview without another reply. A previous-session record proves neither current state nor current write permission. Deleted/system-only threads stay ineligible.
- Treat API `active|pending` as unresolved and `fixed|wontFix|closed|byDesign` as terminal; Azure DevOps owns enum normalization. Unknown state blocks dependent decisions.
- For unresolved threads, if the PR author is the latest meaningful speaker and no reviewer followed up, label `awaiting-reviewer`, except for explicitly selected, verified recovery actions.
- For terminal threads, otherwise skip only when the latest meaningful comment is from the PR author or there is no meaningful comment; retain a thread whose latest meaningful speaker is a reviewer. Retaining discussion never authorizes reopening or overwriting its status.
- The normalized handoff has no reliable status-transition timestamp. Do not claim a reviewer comment occurred after resolution unless the payload proves that order.
- Outdated diff anchors alone are not a skip reason.

## Posting freshness gate

Before the publication preview, capture a canonical expected snapshot through `azure-devops` `scripts/fetch-pr-comments.py --thread-id <id>` with the verified PR target, and compare it with the conversation used for triage. If it differs, re-triage before previewing. Keep its file in OS temp storage. After approval, immediately before each reply POST, re-fetch that exact thread and compare its meaningful conversation/status/deletion state with the preview snapshot. An unavailable or partial refresh blocks dependent actions. The targeted snapshot/CLI contract belongs to Azure DevOps `references/write-actions.md`.

If meaningful comments were added, edited, or deleted, or thread status/deletion changed, invalidate only the affected reply/status grants. Re-triage from the current conversation, skip a now-ineligible thread, or redraft, dry-run, and collect only its missing renewed approval through `workflow-authorization`. Use `clarify-change` for any remaining intent decision. Do not post an old body merely because its dry-run is unchanged. Unchanged independent threads retain approval, but each still needs its own pre-post refresh.

## Status selection and publication

- Recommend `fixed` (human label: Resolved) only for an eligible `accept`/`already-fixed` whose cited fix is effective on the actual remote PR source. If an outgoing push is needed, make the proposal conditional on push/read-back and renewed source verification. Local commits, reachable-but-reverted fixes, and posted replies do not establish resolution.
- Other labels default to keeping their current status. In the same preview the user may explicitly select `closed` for a fully answered question, `byDesign` for an agreed design outcome, `wontFix` for an agreed non-fix, or `active`/`pending`. Do not automatically close disagreement/deferral, reopen terminal threads, or overwrite a different terminal outcome. Already-at-target is a no-op, not this run's achievement.
- Show current → proposed status, rationale, baseline snapshot fingerprint, exact status-helper dry-run, and dependencies beside the existing push/reply preview. Keep each push/reply/status grant separate; approving a reply grants no status write. Accept scoped choices such as “push; reply to 12 and 15; resolve 12; leave 15 active” or “resolve 12 only.” Status-only choices must explicitly remove any planned new-reply dependency. Triage-only never executes status writes.
- Disclose that resolution can satisfy branch comment-resolution policies and enable preconfigured auto-complete/merge automation. Never invoke PR completion, change policies, or toggle auto-complete through this workflow.
- Retain the approved baseline fingerprint separately from the snapshot file. For a status-only action use that exact fingerprint. If a status depends on a new reply, preview the **exact confirmed own reply** as the sole permitted meaningful change.
- For a combined reply and status change, verify the baseline against its saved fingerprint before the reply freshness check. Keep that verified baseline for comparison after POST. Record the server comment ID and confirm authorship and body against read-back. Compare all other meaningful state with the approved baseline. Only when that comparison succeeds, retain the fingerprint of the verified post-reply snapshot and check it in the final offline dry-run. This previewed change needs no second approval. Additional edits, comments, status changes or deletions reopen only affected actions.
- Check the exact target and transition against the grant. Follow the confirmation instructions in Azure DevOps `references/write-actions.md` for `scripts/set-pr-thread-status.py`, passing the retained fingerprint with `--expected-fingerprint`. Never refresh a fingerprint just to clear a mismatch. The writer compares the live thread with that snapshot before its single PATCH.
- Recheck the PR's actual remote source before a fix-dependent status action. If it moved, verify the cited fix remains effective; failed/declined/unconfirmed pushes or replies block dependent status writes. An independently authorized status-only action needs no new reply, but still needs current evidence and the writer's freshness gate.
- Retain the writer's `mutation_attempted`, `write_outcome`, `status_observed`, `verification`, and `status_result`. A confirmed PATCH with failed read-back is partial success. Report a null observation as `unknown`. `observed-after-uncertain-write` means the target was observed without proving this run caused it. Report concurrent changes or uncertain outcomes and never replay PATCH blindly or roll back a later reviewer action.
- Reply posted/status failed: keep the confirmed reply ID and retry **only** a currently authorized status action after refreshing/reconciling. Select recovery IDs before routine filtering on same-run and fresh-invocation recovery. Do not repost the reply; obtain current authority in a fresh conversation instead of replaying a stored grant. Normal author-last threads remain skipped when no explicit recovery action was selected.

## Grouping and dependencies

- Threads with one root cause may share one commit naming all included thread IDs; each thread still gets its own reply.
- Labels and routine plans need no approval. Block unclear dependent changes while independent clear authorized work continues.
- Group final drafts/dry-runs and push/post/status actions into one publication preview without an arbitrary batch limit. Record each operation's grant separately; reopen only materially changed actions.

## Triage output shape

```text
threads:
- T-12 [fix-recommended] /src/order.ts:42 — <point> — evidence: <what the code shows> — plan: <one-line change>
- T-15 [push-back] /src/auth.ts:88 — <point> — evidence: <what breaks or context missing>
- T-17 [unclear] /src/db.ts:10 — <what is ambiguous>
- T-18 [answer] general — <question>
- T-20 [already-fixed] commit abc1234 addresses it
- T-21 [out-of-scope] route to a follow-up
skipped_threads:
- T-09 awaiting-reviewer
```
