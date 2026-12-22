---
name: domain-modeling
description: "Use when resolving conflicting business terms, modeling domain concepts or drafting a glossary. For code interfaces use codebase-design."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Domain Modeling
  version: "3.0.0"
  summary: Keep the project's shared language sharp; propose glossary terms and ADRs, and mutate artifacts only when explicitly requested.
  invocation: model
---

# Domain Modeling

## Purpose

Maintain a shared language between user and agent so both stop translating jargon. A precise glossary makes conversations shorter, code consistently named, and the codebase easier to navigate. This is the *active* discipline — changing the model. Merely *reading* a glossary for vocabulary is a habit any skill can have, not this skill.

## Use When

- A conversation uses vague, overloaded, or conflicting domain terms.
- Writing or editing a `GLOSSARY.md` at the repo root (follow `GLOSSARY-MAP.md` if the repo has multiple contexts).
- A hard-to-reverse, non-obvious decision was just made and needs an ADR in `docs/adr/`.

## Avoid When

- General documentation work — use `technical-writing`.
- Designing a module's interface or shape — use `codebase-design`.

## Workflow

1. **Check the glossary and code.** Read the relevant definitions and behavior before treating a term as unresolved. Surface contradictions with their sources.
2. **Sharpen fuzzy language.** Propose precise canonical terms; keep ordinary code-naming choices agent-owned when the domain meaning is settled.
3. **Stress-test with scenarios.** Invent concrete edge cases that expose meaningful boundaries between concepts.
4. **Resolve remaining meaning.** Ask the user when evidence leaves a genuine domain or authority decision for the user. Resume with its resolved definitions; do not re-confirm them.
5. **Update only when authorized.** Write resolved terms to `GLOSSARY.md` when the glossary edit is requested (create lazily, follow `GLOSSARY-MAP.md` when present); record an ADR in `docs/adr/` only when requested. Discussion returns proposals without mutating files. A glossary contains definitions only: no specs, scratch notes, or implementation details.
6. **Offer ADRs sparingly** — only when all three hold: the decision is hard to reverse, surprising without context, and the result of a real trade-off. Numbered `docs/adr/NNNN-<dash-case-title>.md`.

## Output Contract

```text
terms_resolved:
- term: <canonical term>
  definition: <one or two sentences, no implementation detail>
  replaced: <fuzzy or conflicting usage, or "none">
adrs:
- <proposed ADR or recorded NNNN-title — decision and trade-off; distinguish proposed from written, or "none">
contradictions:
- <glossary-vs-code or user-vs-code mismatch surfaced, or "none">
```

## Handoffs

- Hand off module-shape questions the terminology exposes to `codebase-design`.

- Hand off broad option exploration to `discovery`, not a second decision interview.

## Error Handling

1. If the user rejects a proposed term, retain the reason as a decision-record candidate; the ADR criteria and edit boundary still apply. Recommend the user-invoked `decision-mapping` for a larger unresolved effort; do not start it.
2. If the codebase contradicts both the glossary and the user, carry the three-way mismatch to the user rather than silently choosing an authority.

## Validation Checklist

- [ ] Resolved terms are written to the glossary immediately only when the user explicitly authorized a glossary edit; otherwise no file mutation occurs.
- [ ] Glossary entries carry no implementation details.
- [ ] Fuzzy terms were challenged with concrete scenarios, not accepted.
- [ ] ADRs were offered only for hard-to-reverse, surprising, real trade-offs and written only when explicitly requested.
- [ ] Code contradictions were surfaced, not papered over.
