---
name: technical-writing
description: Use when creating or improving README, AGENTS.md, architecture, workflow, or decision-record docs. Do not use when the primary need is repository discovery or architecture mapping before authoring docs, or when the request is pure code implementation.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Technical Writing
  version: "3.0.0"
  summary: Create accurate technical docs, READMEs, AGENTS.md files, and developer guides with clear structure.
---

# Technical Writing

## Purpose

Create and improve technical documentation, README files, AGENTS.md files, architecture notes, diagrams, and usage docs that help people act correctly.

## Output Format Selection

Choose artifact format based on reader's primary activity.

Use Markdown when artifact is:
- maintained inside repository
- reviewed through diffs
- expected to be edited by developers
- source document for future changes

Use self-contained HTML when artifact is:
- primarily read rather than edited
- shared outside repository
- presented to stakeholders
- printed or archived
- review-ready artifact

Infer the format from the requested artifact and existing repository conventions. Use `clarify-change` only when a material consumption or format decision remains unresolved.

## Workflow
 
1. Identify audience, task, and terminology from the request and available source. Use `clarify-change` for material audience, term, behavior, or purpose decisions that evidence cannot settle; do not silently assume them.
2. Build a clear structure before expanding prose; tag each section with its Diátaxis mode (tutorial, how-to, reference, explanation).
3. Apply requested targeted edits in place, including README.md, AGENTS.md, and workflow guides; preserve unrelated/user-owned content. Use `workflow-authorization` for an unrequested wholesale replacement, not a second confirmation of an already-requested revision.
4. Check commands, paths, and workflow claims against source automatically. Execute commands only within the applicable grants; distinguish source-checked syntax from runtime-verified behavior and list unrun checks.
5. Add only the context needed to make the reader effective.
6. Note remaining gaps, assumptions, or follow-up docs.

## Output Contract

Complete document-handoff fields; use `concise-output` for human delivery without repeating the written document or inserting reporting metadata into its audience-facing text. Default:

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

- Use `workflow-authorization` for scoped document edits, execution, or publication; an existing matching grant remains valid across the handoff.
- Use `clarify-change` for remaining material human decisions, then resume writing without reconfirmation.
- Accepts work from `codebase-onboarding` once the documentation surface is identified.
- Accepts work from `codebase-audit` or `test-strategy` when code or test changes require documentation updates.
- Return the artifact and gaps to the caller; incorporate primitive evidence in its report rather than adding separate exact blocks.

## Error Handling

1. Local: Route unresolved material audience/purpose/term decisions through `clarify-change`; inspect facts rather than asking the user to look them up.
2. Flow: Note missing-source gaps explicitly; do not invent commands, behavior, or policy. Hold only the affected content.
3. Recovery: Preserve unrelated original text and user edits; use targeted patches and show the material diff.

## Human-in-the-Loop

Use `workflow-authorization` when a wholesale replacement, new scope, or external publication lacks a matching explicit grant. A targeted update request authorizes that update, including in an existing top-level document; do not add an overwrite ritual. A request to review prose alone does not authorize edits.

## Validation Checklist

- [ ] Purpose and audience stated before any prose.
- [ ] Document structure defined before expanding sections.
- [ ] Each section in `structure:` tagged with one Diátaxis mode.
- [ ] Commands, paths, and steps checked against source; runtime-unverified claims/gaps labeled accurately.
- [ ] All gaps listed explicitly; none silently omitted.
- [ ] Requested edits preserve unrelated/user-owned content; unrequested wholesale replacement requires matching authority.

See `tests/validation-checklist.md` for the full checklist.

## Assets

- `assets/templates/output.md` — read when producing the standard output structure.
- `assets/examples/happy-path.md` — read when creating a new README.
- `assets/examples/edge-case.md` — read when source material is missing.
- `assets/examples/decision-record.md` — read when producing a decision record.
- `assets/examples/mode-mixed.md` — read when producing a multi-mode README.
- `scripts/validate-output.py` — run when validating output structure. For HTML, pass `--html-artifact path/to/file.html` to validate the actual artifact; without it, validation is metadata-only and MUST NOT claim the HTML was checked.
- `tests/run-validation.py` — run only when test execution is explicitly authorized to validate skill output.
- `tests/validation-checklist.md` — read when reviewing the skill's validation requirements.
- `assets/examples/html-report.md` — read when producing a standalone HTML artifact.
- `assets/templates/html-document.html` — read when selecting HTML output; escape substituted title/header text as HTML text, and use the template's inline styles for screen and print rendering.

## References

- See `references/examples.md` for sample documentation outputs.

## Rules

- `rules/audience-first.md` — read when identifying audience and purpose.
- `rules/command-accuracy.md` — read when documenting commands or paths.
- `rules/structure-over-prose.md` — read when designing document structure.
- `rules/agentsmd-specificity.md` — read when writing AGENTS.md guidance.
- `rules/readme-completeness.md` — read when writing or reviewing a README.
- `rules/decision-capture.md` — read when recording architectural decisions.
- `rules/diataxis-mode.md` — read when assigning Diátaxis modes.
- `rules/output-format.md` — read when selecting Markdown versus HTML output.
