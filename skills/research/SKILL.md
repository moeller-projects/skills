---
name: research
description: Investigate a question against high-trust primary sources and return cited findings, with a Markdown report when requested. Use when the user wants a topic researched, documentation or API facts gathered, a library or tool evaluated, or reading legwork delegated to a background agent while they keep working. Do not use for debugging a concrete failure (use debugging), codebase exploration (use codebase-onboarding), or a question that a quick inline answer can settle.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Research
  version: "3.0.0"
  summary: Investigate primary sources, return cited findings, and create a report only within the requested artifact scope.
  invocation: model
---

# Research

## Purpose

Investigate a question against **primary sources** — official docs, source code, specifications, first-party APIs. Follow every claim back to the source that owns it; never cite a secondary write-up of a source you could have read. Return findings to the caller; a requested report is an artifact, not an automatic side effect of researching.


## Workflow

1. Sharpen the question around the decision it supports. Inspect context first; use `clarify-change` only for an unresolved material user choice.
2. Work inline unless delegation is permitted and useful. A delegated brief names the question, decision, output destination, and limits; a child never starts another child without authorization.
3. Investigate primary sources only. When a secondary source surfaces a claim, open the primary source it points to and cite that instead. Use `workflow-authorization` for any sensitive access, experiment, paid evaluation, or requested write; research alone grants none of those operations.
4. Organize findings by sub-question, every factual claim carrying its source URL or path, and close with what this means for the decision. Write one Markdown file only when the request or active authorized workflow calls for a report; otherwise return the findings inline.
5. For a requested report, use `concise-output`'s artifact-location guidance; routine path selection needs no interview.
6. Deliver cited findings and material confidence gaps through `concise-output`, linking the actual report when written; do not require a fixed summary length.

## Output Contract

Complete research return, stored in the requested report or contributed to the caller; advisory findings remain inline when no artifact is requested.

```text
question: <the sharpened question>
report_path: <absolute path of the Markdown file, or not written — advisory scope>
key_findings:
- <finding — source>
confidence: <what remains unverified or conflicting, or "none">
```

Every key finding MUST name its primary source. A claim no primary source could be found for goes under `confidence`, not `key_findings`.

## Handoffs

- Use `workflow-authorization` for artifact and execution scope.
- Use `clarify-change` for material user choices that evidence cannot settle.
- Hand off decisions the findings unblock to `discovery` or `spec-writing`.
- Recommend `guided-learning` for training-level knowledge gaps; initiation remains the human's choice.

## Error Handling

1. If primary sources conflict, report both with their dates and state which is authoritative for the user's context and why.
2. If the question cannot be answered from accessible sources, say so, list what was searched, and name what access would unblock it.

## Validation Checklist

- [ ] Every cited claim traces to a primary source.
- [ ] The findings state the decision the research supports.
- [ ] Conflicting or unverifiable claims are marked, not smoothed over.
- [ ] A report was written only within artifact scope, using the repository's notes convention when present.
