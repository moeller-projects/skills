# Resolving linked decisions

Keep the active task, resume point and authoritative sources in view. Preserve work-item, requirement, finding and thread IDs. Resolve an ambiguous source first. Eliminate impossible choices using available evidence. Ask the highest-impact unresolved question whose prerequisites are known.

## A decision the user can answer

Explain unfamiliar terms. Offer materially different viable choices, each with a concrete behavioral example. Explain why the recommendation fits. Where only one path remains viable, explain its consequence and the alternative of stopping or reframing. Allow combinations, rejection, free text and “not sure”.

> Who can export customer data?
>
> A. Administrators only (recommended). This reuses the current access rule. An administrator can export, while a support agent cannot.
>
> B. Administrators and assigned support agents. A support agent can export during an assigned case and loses access when the assignment ends.
>
> You can describe another rule or say you're unsure.

Wait for the answer. Preserve its meaning even when it differs from every option. Check success and failure examples against the constraints. Reopen only affected decisions. A named owner or deadline still leaves an unknown open. Silence supplies no decision.

## Returning to the task

A scope answer does not establish a work-item creator's approval. Preserve any missing owner acknowledgment. A confirmed defect remains a defect even if deferred. For finding IDs distinguish a change now, a follow-up, no action with rationale, or unresolved scope.

Use the existing conversation or caller's artifact. For one question, return the answer, rationale, effects and remaining blocker. When several choices interact, summarize as needed.

```text
status: awaiting-answer|ready|blocked
sources: <paths, revisions and IDs>
goal: <observable outcome>
scope:
- IN: ...
- OUT: ...
decisions:
- <choice, rationale and affected IDs>
acceptance_examples:
- <input or action -> observable result>
unknowns:
- <evidence, explicit exclusion, or blocker and next action>
finding_dispositions:
- <ID, disposition and reason>
artifact_delta:
- <proposed edits>
resume_at: <caller step and unresolved permissions>
```

Resume settled work without a final confirmation round. Preserve exclusions and stop only dependent actions. A discussion can end with proposed changes. Do not silently turn it into file edits, external actions or a new user workflow.
