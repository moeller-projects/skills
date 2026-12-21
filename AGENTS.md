# Working on this repository

This repository contains reusable agent skills under `skills/<kebab-case-name>/`. The root [README](README.md) is the user-facing catalog; each skill's `SKILL.md` is its agent-facing entry point.

## Skill layout

- A skill directory MUST contain `SKILL.md`. Add supporting directories only when used. Do not add `README.md`, `CHANGELOG.md`, or installation/process documents to a skill directory.
- Keep `SKILL.md` frontmatter limited to Agent Skills specification fields: `name`, `description`, `license`, `compatibility`, `metadata`, and `allowed-tools`. Store repository-specific `title`, `version`, `summary`, and `invocation` inside the `metadata` mapping. `metadata.json` is generated from that frontmatter plus `catalog.json`; regenerate it with `sync_manifests.py`.
- `allowed-tools`, when present, MUST be a space-separated string of pre-approved tools, not a YAML list.
- Keep `SKILL.md` concise. Put detailed workflows in `references/`, focused guidance in `rules/`, examples/templates in `assets/`, and executable helpers in `scripts/` where needed. Every bundled resource MUST be linked directly from `SKILL.md` with a stated use condition. Avoid reference chains.
- Make minimal, skill-scoped changes; update links and descriptions in the root README if the catalog or use cases change.

## Invocation classes

Every skill is exactly one of two invocation classes, recorded as `metadata.invocation` (default `model`):

- **Model-invoked** (`invocation: "model"`): reusable discipline the agent reaches for autonomously when the task fits. The `description` carries the full triggering burden: what it does, when to use it, and when not to. Most skills are model-invoked.
- **User-invoked** (`invocation: "user"`): an orchestrator that fires only when the human names it (e.g. `implement-workitem`, `session-retro`, `session-handoff`). Its `description` is human-facing orientation, not a trigger; do not stuff it with model-facing trigger clauses. On harnesses that support it, apply `disable-model-invocation: true` at install time.

A user-invoked skill may compose model-invoked skills, but MUST NOT invoke another user-invoked skill — chaining orchestrators is the human's job. `skill-routing` is a model-invoked capability resolver, not a workflow launcher; user-invoked selections remain recommendations.

## Composition over duplication

Shared discipline lives in exactly one model-invoked primitive; other skills link to it by name in their Handoffs section. Declare required composition explicitly in `catalog.json` `requires` (an array, `[]` for none); the generator validates model-only dependencies instead of guessing them from prose. Recommendations and neighboring handoffs are not required composition. A thin wrapper should not copy its primitives' content.

Use `skill-routing` only for variable selection seams. Define mappings once in `catalog.json` `capabilities`; do not require every skill to have a route. Fixed canonical dependencies stay named and explicit. Registry candidates do not become installation dependencies; retain concrete `requires` for providers a caller actually composes.

`clarify-change` owns genuine user-decision questions; `workflow-authorization` owns permission scope/reuse; `work-item-alignment` owns work-item traceability; `stack-design` owns tool-neutral PR layers; `concise-output` owns human delivery. Keep domain methods and the complete final payload with their caller. Resolving a decision returns to that already-authorized caller, not a newly started user workflow. Do not invent extra continuation prompts or let a policy edit authorize its own previously prohibited operations.

Fix at the source. When an eval or review fails, repair the one canonical rule and replace any restatement with a pointer. Record a Gotcha once.

## Versioning

`metadata.version` is a semver string, mirrored into `metadata.json` by `sync_manifests.py`.

- **Patch** — wording, formatting, link, or hygiene changes with no behavior change.
- **Minor** — new optional behavior, a new bundled resource, or a new handoff that existing users can ignore.
- **Major** — a broken contract, renamed field, changed CLI, or removed flag.

## Generated files

`metadata.json`, `skills/skill-routing/assets/routes.json`, the README skill table, and the validation-runner lists are generated. Edit the source — `SKILL.md` frontmatter, `catalog.json`, or the README row order — then regenerate with `sync_manifests.py` and `sync_readme.py`. Do not hand-edit generated output; `--check` fails on drift.

## Repository scripts

- `scripts/install.py` — installs a skill with its explicitly declared model-invoked `requires` closure; dry-run by default. Refresh installed copies after invocation changes; do not silently delete retired skill directories.
- `skills/skill-forge/scripts/` — `validate_skill.py` (spec + layout), `repo_lint.py` (repo hygiene and handoff graph), `sync_manifests.py`, `sync_readme.py`.

## Change workflow

1. Read the affected skill's `SKILL.md`, `metadata.json`, and every relevant bundled file before editing.
2. Update the entrypoint and explicit catalog dependencies, then regenerate manifests and catalog sections. The `description` carries activation; preserve the output contract unless changing it is requested. Run `sync_manifests.py` after editing frontmatter, dependencies, or capability registrations and `sync_readme.py` for catalog/runner changes.
3. Review paths, commands, links, and versions against the tree.

<!-- generated:agents-validation-runners -->
Skills with `tests/run-validation.py` are `azure-devops`, `codebase-audit`, `codebase-onboarding`, `debugging`, `discovery`, `git-planning`, `incident-response`, `operations`, `pr-review`, `skill-forge`, `skill-routing`, `spec-writing`, `task-planning`, `technical-writing`, `test-strategy`; run one only when test execution is explicitly authorized.
<!-- /generated:agents-validation-runners -->

There is no root-level suite.
