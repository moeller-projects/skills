# Triage Labels

## Labels and verdict mapping

| Label | Meaning | `review-response` verdict | Planned action |
|---|---|---|---|
| `accept` | Reviewer is right; a change is needed. | `accepted` | Apply the fix within authorized scope and cite its commit. |
| `push-back` | Reasoned disagreement. | `declined` | Explain the technical reason and invite discussion. |
| `unclear` | The requested change is ambiguous. | `clarification-needed` | Investigate facts, then use `clarify-change` for a user decision or draft a separately authorized reviewer question; do not guess. |
| `answer` | Reviewer asked a question and no code change is needed. | `answered` | Answer with code or documentation evidence. |
| `already-fixed` | A later commit already addressed it. | `accepted` | Cite the verified commit; do not claim a new change. |
| `out-of-scope` | Valid feedback belongs outside this PR. | `declined` | Explain the scope boundary and propose a follow-up; creating it needs its own grant. |
| `awaiting-reviewer` | The last speaker is the PR author. | none | Skip and report the thread. |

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
- T-12 [accept] /src/order.ts:42 — <point> — evidence: <what the code shows> — plan: <one-line change>
- T-15 [push-back] /src/auth.ts:88 — <point> — evidence: <what breaks or context missing>
- T-17 [unclear] /src/db.ts:10 — <what is ambiguous>
- T-18 [answer] general — <question>
- T-20 [already-fixed] commit abc1234 addresses it
- T-21 [out-of-scope] route to a follow-up
skipped_threads:
- T-09 awaiting-reviewer
```
