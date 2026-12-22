---
name: codebase-onboarding
description: "Use when mapping an unfamiliar repo, architecture, entry points and conventions before editing. For bug hunting use codebase-audit."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Codebase Onboarding
  version: "4.1.0"
  summary: Map repository architecture, entry points, conventions, hotspots, and onboarding artifacts for fast execution.
---

# Codebase Onboarding

## Purpose

Scan repositories, infer architecture, detect entry points, extract conventions, identify hotspots, and produce onboarding artifacts that accelerate future work.

## Workflow

1. Identify major packages and their responsibilities. Trace a request or build through its actual launch point, handlers and dependencies.
2. Cite repeated examples of conventions. Identify high-impact areas, their dependents and the evidence behind each risk.
3. Return a map with confidence limits. Leave discovered commands unexecuted and write files only when requested.

## Output Contract

Return the map as sectioned text.

```text
repo_map:
- area or package — one-line responsibility and observed scope

entrypoints:
- path or command — why it matters and kind (runtime, build, test, or CI)

conventions:
- observed convention with a concrete source or example

hotspots:
- area — concrete change risk and reason

agent_artifacts:
- artifact — how to use it
```

Every section MUST contain substantive entries. If a section genuinely has no applicable content, use exactly `- none`; do not use empty lists or infer absence from omitted sections. Each section is validated independently, and entries MUST describe observed repository content rather than generic advice.

## Handoffs

- Hand off to `codebase-audit`, `test-strategy`, `technical-writing`, or `operations` once the repository map identifies the concrete code, test, documentation, or operational surface to change.
- Hand off to `discovery` instead when the next question is strategic or cross-repository rather than repository-specific.

## Error Handling

Mark inaccessible paths with a reason. Qualify churn inferred from shallow history as an estimate. Continue through available paths and explain how to fill the gaps. Recheck the top-level map if observations conflict.

## Assets

- `assets/templates/output.md` — read when formatting the onboarding artifact.
- `assets/examples/happy-path.md` — read for a monorepo onboarding example.
- `assets/examples/edge-case.md` — read when access is partial or paths are restricted.

## References

- `references/artifact-schema.md` — read when producing or checking the output schema.

## Rules

- `rules/architecture-map.md` — read when tracing flows across packages.
- `rules/convention-extraction.md` — read when inferring project conventions.
- `rules/entrypoint-detection.md` — read when distinguishing launch paths from helpers.
- `rules/hotspot-identification.md` — read when assessing churn or change risk.

## Tests

- `tests/validation-checklist.md` — use when reviewing a partial or reusable repository map.
