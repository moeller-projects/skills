---
name: technical-writing
description: "Use when creating or revising documentation, README, AGENTS.md, decision records and developer guides. For requirements use spec-writing."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Technical Writing
  version: "4.1.0"
  summary: Create accurate technical docs, READMEs, AGENTS.md files, and developer guides with clear structure.
---

# Technical Writing

## Purpose

Create and improve technical documentation, README files, AGENTS.md files, architecture notes, diagrams, and usage docs that help people act correctly.

## Workflow

1. Identify the reader, their knowledge level, purpose and next action. Follow the requested format and project conventions. Prefer Markdown for maintained sources and self-contained HTML for presentation.
2. Outline before writing. Tag each section in the handoff with its Diátaxis mode. Use short steps and headings for navigation.
3. Make targeted revisions and preserve unrelated edits. Verify paths, flags and behavior against the source. Distinguish runtime checks from source inspection. Inspect rendered HTML when producing it.
4. State assumptions, checks and remaining gaps. Hold only content that depends on missing evidence.

## Output Contract

Keep the document separate from the following handoff fields.

```text
doc:
- purpose:
- audience:
- structure:
  1. <section> [tutorial|how-to|reference|explanation] — <scope>
- format:
  - type: markdown|html
  - reason:
- artifact:
  - <filename>

changes:
- ...

gaps:
- ...
```

## Handoffs

- Accepts work from `codebase-onboarding` once the documentation surface is identified.
- Accepts work from `codebase-audit` or `test-strategy` when code or test changes require documentation updates.
- Return the artifact and gaps to the caller; incorporate primitive evidence in its report rather than adding separate exact blocks.

## Assets

- `assets/templates/output.md` — read for a detailed document handoff template.
- `assets/examples/happy-path.md` — read for a worked README example.
- `assets/examples/edge-case.md` — read when source material is missing.
- `assets/examples/decision-record.md` — read for a worked architecture decision.
- `assets/examples/mode-mixed.md` — read for an example of a multi-mode README.
- `assets/examples/html-report.md` — read for an example of an HTML report.
- `assets/templates/html-document.html` — read when selecting HTML output; escape substituted title/header text as HTML text, and use the template's inline styles for screen and print rendering.

## Rules

- `rules/agentsmd-specificity.md` — read when editing agent instructions.
- `rules/audience-first.md` — read when readers have different roles or experience.
- `rules/command-accuracy.md` — read when documenting commands, paths or flags.
- `rules/readme-completeness.md` — read when reviewing README coverage.
- `rules/structure-over-prose.md` — read when reorganizing a dense guide.
- `rules/decision-capture.md` — read when recording architectural decisions.
- `rules/diataxis-mode.md` — read when a section mixes reader goals.
- `rules/output-format.md` — read for HTML requirements or an unsettled format choice.

## Tests

- `tests/validation-checklist.md` — use when reviewing an artifact for publication.
