---
name: skill-forge
description: Create new Agent Skills and refactor existing ones to production grade, compliant with the agentskills.io open specification. Use when the user asks to create, build, scaffold, write, improve, refactor, audit, review, fix, validate, or package a skill (a directory containing SKILL.md with YAML frontmatter). Covers spec-compliant frontmatter (name/description limits), triggering-optimized descriptions, progressive disclosure structure, scripts/references/assets organization, validation, and .skill packaging — even when the user just says "make this skill better" or "check my skill".
compatibility: Requires Python 3.8+ to run the bundled scripts (stdlib only; PyYAML optional). The guidance in SKILL.md and references/ works without it.
license: MIT
metadata:
  title: "Skill Forge"
  version: "2.2.0"
  summary: "Create and refactor skills with explicit composition, shared decision/permission primitives, static validation, and authorized behavioral evaluation."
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

1. Gather real usage examples and triggering near-misses from supplied material.
   Investigate available facts first. Use `clarify-change` only when a remaining
   user decision affects scope, intended behavior, or an ambiguous source.
2. Choose the smallest coherent skill boundary. Reuse an existing model-invoked
   primitive for shared discipline; keep user-invoked wrappers thin and do not
   chain them automatically. Move detail to resources only when needed.
3. Use `workflow-authorization` for actual helper effects. Requested local
   scaffolding, edits, and manifest/catalog generation are local artifact work;
   ordinary static validation/lint is inspection. Do not blanket-gate every
   script, infer test permission from implementation, or authorize this migration
   from the rule text being edited. Tests, evaluations, installs, and packaging
   still need applicable operation grants. Reuse existing grants without another
   confirmation at each step.
4. Scaffold with `scripts/init_skill.py` when helpful, or edit the existing skill.
   Keep specification frontmatter only, useful imperative instructions, a precise
   description, and direct resource links with use conditions. Preserve unrelated
   content and existing output contracts unless the requested change revises them.
5. In this repository, declare composed model primitives explicitly in
   `catalog.json` `requires`, using `[]` for none. Recommendations and neighboring
   handoffs are not installation dependencies. Put variable-selection mappings
   in top-level catalog `capabilities`, keeping fixed canonical references direct.
   Regenerate manifests and the bundled registry with `scripts/sync_manifests.py`
   and catalog sections with `scripts/sync_readme.py`.
6. Run static `scripts/validate_skill.py <dir> --strict` and repository lint as
   applicable, read the reports, and fix errors. These do not execute skill tests
   or establish activation/workflow correctness. Inspect behavioral cases without
   running them when evaluation permission is absent; state that gap honestly.
7. Package only when requested/authorized, using `scripts/package_skill.py` after
   validation. Measure shared-rule changes with authorized behavioral evaluations
   before claiming improvement. Otherwise report the implementation and its
   unmeasured behavior separately.

## Handoffs

- Use `clarify-change` for actual user decisions, not facts already inspectable
  from the skill or repository. Resume the authorized authoring task afterward.
- Use `workflow-authorization` before helper execution or an approval request;
  classify effects rather than requiring permission just because a file is a script.
- Use `concise-output` for human authoring/audit delivery; retain complete findings
  and verification limits in the requested artifact or caller record.

## Scripts

- `scripts/init_skill.py <name> --path <dir>` — use for requested local scaffolding.
- `scripts/validate_skill.py <dir> [--json] [--strict]` — use for static frontmatter,
  manifest identity/tool, and resource-discovery validation, not behavioral proof.
- `scripts/repo_lint.py [--json] [--only CHECK]` — use for repository-wide hygiene,
  explicit dependency/manifest and capability-registry checks, direct resource
  links, handoff graph, canonical phrase invariants, duplicate prose, and spacing. Known findings live
  in the root baseline; fix a defect before shrinking its entry.
- `scripts/sync_manifests.py [--check]` — use to generate manifests and the bundled
  capability registry from frontmatter and catalog declarations, or check drift
  without writing.
- `scripts/sync_readme.py [--check]` — use to generate README catalog/runner lists
  and the AGENTS runner list, or check drift without writing.
- `scripts/package_skill.py <dir> [out-dir] [--strict]` — use for authorized
  packaging; validation precedes archive creation and excludes generated archives.
- `tests/run-validation.py [--include-packaging]` — run only with test permission
  to exercise malformed contracts, resource discovery, dependency/registry
  generation and lint, install closure, and Pi invocation overlays. Installer cases
  are skipped when the root installer is absent from a standalone distribution.
  Packaging cases additionally require packaging permission and disposable archives.

## References

- `references/authoring.md` — read for new skills, invocation choice, explicit
  dependencies, descriptions, resource structure, and script design.
- `references/refactoring.md` — read for audits, production hygiene, trigger
  tuning, and the authorized evaluation loop.
- `references/measuring-rule-changes.md` — read before broadly composed rule
  changes or when measuring whether a rule earns its context.
- `references/specification.md` — read for normative field constraints and the
  difference between static checks and behavioral evidence.

## Gotchas

- Descriptions carry activation; body-only trigger clauses are invisible at discovery.
- Names must match directories, with lowercase letters/digits/single hyphens and
  at most 64 characters. Descriptions have a 1024-character hard limit.
- Only `name`, `description`, `license`, `compatibility`, `metadata`, and
  `allowed-tools` belong at frontmatter top level; tool declarations are strings.
- Every bundled resource needs a direct entrypoint link and use condition.
- Metadata and catalog tables are generated; edit their sources, not their output.
- Invocation/name/permission-contract changes need appropriate major versions and
  updated callers, fixtures, evaluations, and installed copies. A Pi user-only
  overlay disappears only when the installed entrypoint is actually refreshed.
- Record a Gotcha once, at its canonical owner; callers carry pointers, not copies.
