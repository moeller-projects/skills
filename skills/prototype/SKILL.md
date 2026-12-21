---
name: prototype
description: Build throwaway code that answers one design question. Use when a design question is hard to settle on paper — sanity-checking whether a state model or logic feels right, or exploring what a UI should look like — and a runnable artifact would resolve it faster than discussion. Do not use for production implementation (use plan-execution or test-driven-development), reproducing a bug (use debugging), or questions that a quick discussion can settle.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Prototype
  version: "2.0.0"
  summary: Answer one design question with throwaway code; distinguish observed results from unrun experiments and separately scoped design capture.
  invocation: model
---

# Prototype

## Purpose

A prototype is **throwaway code that answers a question**. The question decides the shape; getting the branch wrong wastes the whole prototype.


## Workflow

1. **Name the question** the prototype must answer, in one sentence. Inspect available context and use `discovery` for option exploration; use `clarify-change` only if a material user-owned question or constraint remains.
2. **Pick the branch:**
   - *Logic / state model* → a single shareable HTML file (or minimal script) that pushes the state machine through the cases hard to reason about on paper, drivable by a non-developer.
   - *UI* → several radically different variations on one route or page, switchable without editing code (URL param or a small switcher).
   If genuinely ambiguous, default to whichever branch matches the surrounding code (backend module → logic; page or component → UI) and state the assumption at the top of the artifact.
3. **Create only the requested artifact** under the prototype rules below. Use `workflow-authorization` for local edits and any experiment, build, install, branch, or external write; authoring a prototype does not itself permit running it or changing production code.
4. **Report the evidence and verdict**: answer the question from observed use, or label it unresolved and name the unrun experiment. Static plausibility is not a validated result.
5. **Capture within scope**: preserve the prototype at a clearly marked scratch path or authorized throwaway branch. Propose the decision and source link for the spec or ticket; apply that capture only within a matching edit/write grant. Do not silently edit design artifacts or production code.

## Prototype Rules

1. **Throwaway from day one, and clearly marked as such** — placed near the code it prototypes, named so no reader mistakes it for production.
2. **Trivial to run** — one command or one double-click; no setup thinking required.
3. **No persistence by default** — state lives in memory; persistence is what the prototype is *checking*, not something it depends on.
4. **Skip the polish** — no tests, no error handling beyond what makes it runnable, no abstractions. The point is to learn fast.
5. **Surface the state** — after every action or variant switch, render the full relevant state so the user sees what changed.

## Output Contract

```text
question: <the one-sentence design question>
branch: logic|ui
artifact: <absolute path or throwaway branch>
verdict: <observed answer, or unresolved with the precise evidence gap>
fold_back:
- <what should change in the real design, or "none — idea rejected">
capture: <prototype source path and any authorized design capture, or proposed capture not applied>
```

`verdict` MUST answer the stated question when observed evidence supports it; otherwise state what remains unverified. "It works" and an unrun demo are not evidence.

## Handoffs

- Use `workflow-authorization` for creation, experiments, and capture boundaries.
- Use `clarify-change` for a remaining material user decision, then return to this workflow.
- Hand off a settled design to `spec-writing` or `task-planning`.
- Propose a rejected idea's load-bearing reason to `domain-modeling` as an ADR candidate; record it only when requested.

## Error Handling

1. If the prototype cannot be made trivially runnable in the project's environment, shrink the question until it can.
2. If the user starts treating the prototype as the implementation, stop and restate the throwaway contract before continuing.

## Validation Checklist

- [ ] The question is one sentence; the verdict answers it from observations or states the exact evidence gap.
- [ ] The artifact is marked throwaway and trivial to run.
- [ ] No tests, persistence, or polish were added.
- [ ] Experiments were run only within matching grants; unrun checks are explicit.
- [ ] Design capture was applied only when authorized, otherwise proposed; the prototype stays clearly throwaway.
