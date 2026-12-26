---
name: skill-forge
description: "Use when creating, auditing, fixing, validating or packaging Agent Skills, SKILL.md and bundled resources. Excludes ordinary application code."
compatibility: Requires Python 3.8+ to run the bundled scripts (stdlib only; PyYAML optional). The guidance in SKILL.md and references/ works without it.
license: MIT
metadata:
  title: "Skill Forge"
  version: "4.2.0"
  summary: "Create, refactor and validate skills with explicit dependencies and behavioral evaluations."
  invocation: "model"
  spec: agentskills.io
---

# Skill Forge

Ground skills in concrete domain material: existing docs, code, transcripts, and
observed corrections. Generic instructions and duplicated doctrine rarely earn
their context.

## Choose the workflow

- **Create:** read `references/authoring.md` for scope, invocation, descriptions,
  instruction patterns, and explicit composition.
- **Refactor or audit:** read `references/refactoring.md` for the rubric and
  evaluation-driven iteration, then inspect the affected entrypoint, manifest,
  and bundled resources before changing them.
- **Shared rule change:** read `references/measuring-rule-changes.md` before
  shipping broadly composed rule text; static lint alone does not prove behavior.
- **Format uncertainty:** read `references/specification.md` for field limits
  and the validator's checking scope.

## Workflow

1. Gather real examples and near-misses. Inspect the affected skill and its callers.
2. Keep the skill focused. Trace routine and exceptional paths. Load detailed guidance only where needed. Keep universal behavior in the working agreement.
3. Inspect helper effects. A policy edit cannot authorize its own previously prohibited operations.
4. Keep portable frontmatter, precise descriptions and direct links with use conditions. Preserve existing output contracts unless asked to change them.
5. Declare model dependencies under `requires` and external `skill://` integrations under `optional` in `catalog.json`. Regenerate manifests and catalog sections.
6. Run `scripts/validate_skill.py <dir> --strict`, repository lint and affected local runners. Separate static findings from observed model behavior.
7. Package only when requested. Measure shared-rule changes before claiming a behavioral improvement.

## Scripts

- `scripts/init_skill.py <name> --path <dir>` — use for requested local scaffolding.
- `scripts/validate_skill.py <dir> [--json] [--strict]` — use for static frontmatter,
  manifest identity/tool, and resource-discovery validation, not behavioral proof.
- `scripts/repo_lint.py [--json] [--only CHECK]` — use for repository-wide hygiene,
  unique names across groups, core-only dependencies for core skills,
  explicit dependency/manifest and optional integration checks, direct resource
  links, handoff graph, canonical phrase invariants, duplicate prose, and spacing. Known findings live
  in the root baseline; fix a defect before shrinking its entry.
- `scripts/sync_manifests.py [--check]` — use to generate or check manifests from the catalog and skill frontmatter.
- `scripts/sync_readme.py [--check]` — use to generate README tables by group and runner lists
  and the AGENTS runner list, or check drift without writing.
- `scripts/package_skill.py <dir> [out-dir] [--strict]` — use for authorized
  packaging; validation precedes archive creation and excludes generated archives.
  It refuses files that usually hold secrets, such as `.env` and private keys, and
  symbolic links that leave the skill. It checks names, so read the contents yourself.
- `tests/run-validation.py [--include-packaging]` — run for parser, invocation, manifest and dependency regressions. Use the optional flag for disposable packaging checks when requested.

## Gotchas

- Names and descriptions guide discovery. The body supplies instructions after activation.
- Names must match directories, with lowercase letters/digits/single hyphens and
  at most 64 characters. Descriptions have a 1024-character hard limit.
- Use the frontmatter fields in `references/specification.md`. Check the
  invocation settings there when creating a user-invoked skill.
- Every bundled resource needs a direct entrypoint link and use condition.
- Metadata and catalog tables are generated; edit their sources, not their output.
- Invocation/name/permission-contract changes need appropriate major versions and
  updated callers, fixtures, evaluations, and installed copies.
- Record a Gotcha once, at its canonical owner; callers carry pointers, not copies.
