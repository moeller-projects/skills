# Rule: Normalization Precedence

> Impact: high

## Description

Normalization must preserve source fidelity by preferring explicit identifiers, authoritative Azure DevOps fields, and structured missing-data signals over inferred replacements.

## Apply When

- Normalizing Azure DevOps work items, PR comments, anchors, or metadata into the shared handoff contract.

## Checks

- Treat a validated PR URL as a single identity. Its organization, project, repository and PR number override environment defaults. Supply either that URL or an explicit set of identifiers. Resolve conflicting user inputs before any write.
- With a single explicit target, include another source only when requested. Preserve missing-source warnings on partial reads.
- Prefer the standard acceptance-criteria field before the custom fallback. A bug with an empty description can use its repro steps. Preserve Markdown as written, including angle brackets in code.
- Unknown line anchors stay `null` instead of being coerced to `0`.
- Missing data is surfaced with structured warning lists instead of inline prose.

## Anti-Pattern

Inventing fallback values during normalization that make incomplete Azure DevOps data look authoritative.
