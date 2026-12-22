# Linked decisions

Keep a short list of unresolved choices. Ask about prerequisites first. After each answer, check a success case and a failure case. Drop questions the answer settled. Reopen only choices it invalidated.

For example, the user wants scheduled exports and needs to choose who can download them. Reports can outlast a support assignment.

> **When should we check access?**
>
> A. **At scheduling and download (Recommended).** This protects customers after reassignment. An agent who loses access overnight cannot download yesterday's report.
>
> B. **At scheduling only.** An agent can finish a handover by downloading a report requested before reassignment.
>
> You can suggest another rule or say you're unsure.

If the user says “Cancel pending reports on reassignment,” keep that rule. The remaining question concerns reports already generated. If the user also says “Delete completed reports immediately,” skip it.

For several decisions, give a compact record in chat. Honor any requested format.

## Example after both decisions

```text
status: ready
sources: export proposal, user answers
goal: End export access when an assignment ends.
scope:
- IN: pending and completed reports for the former agent
- OUT: changing access for other agents
decisions:
- Cancel pending exports and delete completed reports to prevent access after reassignment.
acceptance_examples:
- Current assignee requests a report -> report is available.
- Former assignee opens a saved link -> download is denied.
unknowns: none
finding_dispositions: none
artifact_delta: propose adding both cases to the export requirements
resume_at: requirements review
```

Use `awaiting-answer` while waiting for the user and `blocked` when required evidence is unavailable. Name what would resolve the blocker. Keep unresolved scope visible until explicitly excluded. Reserve `ready` for settled decisions. It grants no permission to act.
