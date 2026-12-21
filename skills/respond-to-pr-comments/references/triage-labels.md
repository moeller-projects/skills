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
- For active threads, if the PR author is the latest meaningful speaker and no reviewer followed up, label `awaiting-reviewer`.
- For resolved threads, skip only when the latest meaningful comment is from the PR author or there is no meaningful comment; retain a thread whose latest meaningful speaker is a reviewer.
- The normalized handoff has no reliable status-transition timestamp. Do not claim a reviewer comment occurred after resolution unless the payload proves that order.
- Outdated diff anchors alone are not a skip reason.

## Posting freshness gate

Keep the meaningful comments used for triage, including their IDs, authors, content, update timestamps, and deletion flags, plus thread status and deletion state. After the combined publication approval, immediately before each reply POST, re-fetch that thread through `azure-devops` and compare it with this snapshot. An unavailable or partial refresh blocks that reply.

If meaningful comments were added, edited, or deleted, or thread status/deletion changed, invalidate only that reply's affected grant. Re-triage from the current conversation, skip a now-ineligible thread, or redraft, dry-run, and collect only its missing renewed approval through `workflow-authorization`. Use `clarify-change` for any remaining intent decision. Do not post an old body merely because its dry-run is unchanged. Unchanged independent threads retain approval, but each still needs its own pre-post refresh.

## Grouping and dependencies

- Threads with one root cause may share one commit naming all included thread IDs; each thread still gets its own reply.
- Labels and routine plans need no approval. Block unclear dependent changes while independent clear authorized work continues.
- Group the final drafts/dry-runs and push/post actions into one publication preview without an arbitrary batch limit. Record each operation's grant separately; reopen only materially changed actions.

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
