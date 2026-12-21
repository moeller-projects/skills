# Delivery examples

Illustrative outcomes, not claims that these operations ran. The full record and
human reply serve different consumers; do not generate a second report when a
canonical record already exists.

## Implementation

**Avoid:** a phase recap, three artificial steps, each primitive's status block,
and the complete task/evidence ledger pasted into chat.

**Human reply:**

> Updated retry handling and its callers. Tests were not run because execution
> was not authorized.
>
> Details: `.lukas/retry-report.md`

**Full record:** required domain fields, changed paths, task/review state, exact
verification gaps and revision context. Written tests remain unverified without
observed runs.

## Progress

**Avoid:** repeating the full six-layer stack after every operation.

**Human update:**

> Layer 4's CI failed; landing is blocked. The stack record has the failure details.

**Full record:** every layer's observed branch, PR, target, review, containment,
and check state, plus the real next action. Update the record instead of copying
unchanged rows into chat. Do not run checks merely to format an update.

## Review

**Human reply:**

> Changes required: F1 can lose an update. Runtime checks remain unrun.
>
> Findings: `.lukas/review-report.md`

**Full record:** complete findings with locations/evidence, verdict, inspection
limits, residual risks, and every required alignment row. A clean audit may use
explicit no-finding/no-action markers; do not manufacture a patch plan.

## Direct answer

**Question:** “The glossary defines the contracting organization as customer.
Should this label say customer or user?”

**Answer:** “Use ‘customer’ to match the glossary.”

No new file, boilerplate footer, glossary edit, or invented next task is needed.

## Delivery unavailable

> I could not write `.lukas/review.md`: access was denied. Here is the full review.

Then return the complete required contract, even if it is longer than the usual
chat summary. Do not link a nonexistent file or silently replace the contract
with its verdict.

## Exceptions

- **Exact JSON/data return:** return the required object, not “Saved routing
  details.” Do not add a fence, preamble, or artifact when only JSON was requested.
- **Decision:** retain the caller's one illustrated question, justified
  recommendation, and free-text/not-sure support in chat.
- **Permission:** keep exact targets, proposed actions, consequences, and material
  gaps visible. A record link does not replace meaningful action approval.
- **Primary deliverable:** return a requested rewrite, code snippet, or full
  explanation directly; do not surround it with another output-contract wrapper.
- **External reply:** preserve the approved audience-appropriate body. A compact
  internal triage line is not the text to post.
- **Cross-machine handoff:** a local `.lukas/` path is not a shared delivery.
  Preserve accessible contents/exports or state the missing access precisely.
