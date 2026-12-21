# Authoring craft: writing skills that work

Read this when creating a new skill or rewriting a skill's content.

## Contents

- [Choose the invocation class](#choose-the-invocation-class)
- [Compose, don't duplicate](#compose-dont-duplicate)
- [Separate payload from delivery](#separate-payload-from-delivery)
- [Ground the skill in real expertise](#ground-the-skill-in-real-expertise)
- [Spend context wisely](#spend-context-wisely)
- [Scope coherent units](#scope-coherent-units)
- [Calibrate degrees of freedom per part](#calibrate-degrees-of-freedom-per-part)
- [Descriptions that trigger](#descriptions-that-trigger)
- [Instruction patterns](#instruction-patterns-use-what-fits)
- [Progressive disclosure structure](#progressive-disclosure-structure)
- [Bundled scripts](#bundled-scripts)
- [What never belongs in a skill](#what-never-belongs-in-a-skill)

## Choose the invocation class

Every skill is either **model-invoked** (default) or **user-invoked**, recorded as
`invocation` in the `metadata` mapping:

- **Model-invoked** (`invocation: "model"`): the agent fires it autonomously when
  the task fits. The description is an always-loaded context pointer, so it must
  carry the trigger branches — what it does, when to use it, when not to.
- **User-invoked** (`invocation: "user"`): an orchestrator that fires only when
  the human names it. Write the description for the human, not the model; skip
  model-facing trigger clauses. User-invoked skills may compose model-invoked
  ones, never each other.

Pick model-invocation only when the agent must reach the skill on its own or
another skill must compose it. An orchestrator nobody but the human should start
is user-invoked: it costs no discovery context.

## Compose, don't duplicate

Shared discipline belongs in exactly one model-invoked primitive. When two skills
need the same guidance, extract the primitive and link it by name from both
(Handoffs or an inline "call X" line). A skill that mostly forwards to one or two
primitives is a thin wrapper: say so in one line instead of copying content.
For variable implementations, use `skill-routing` with a task capability and
verified context, not another human-facing router or a copied provider matrix.
Keep known canonical primitives explicit; routing everything adds no value.

In this repository, list composed model primitives explicitly in `catalog.json`
`requires` and regenerate manifests. Do not infer dependencies from English verbs
or list upstream inputs, downstream recommendations, and user-only workflows as
required composition. Capability mappings belong in top-level `catalog.json`
`capabilities`, compiled into the resolver's bundled registry. Register only real
selection seams; not every skill needs a capability. Rules have a `skill` and
optional flat string-valued `when` context; overlapping rules are invalid, not
ordered fallbacks. Target invocation comes from its entrypoint.

Routing candidates are optional, not dependencies of the resolver. A caller that
actually composes conditional providers must retain their concrete model-invoked
`requires`; a lookup or recommendation does not install them. Do not remove named
dependencies in favor of unresolved capabilities. Regenerate manifests and the
registry together; keep one final caller report, with primitive results as values.

Use `clarify-change` for genuine remaining user decisions and
`workflow-authorization` for permission handling. Do not create another interview
cadence, blanket script gate, per-task continuation prompt, or approval ledger in
each workflow. Internal reviews and evidence checks are automatic gates; approval
is needed only at an uncovered decision or action boundary.

## Separate payload from delivery

Define the result's consumer, complete domain payload, and delivery separately.
An `Output Contract` is not automatically a human-chat template. Reuse
`concise-output` for presentation; declare that composition in `requires` when
used, rather than copying its delivery policy. Keep it a presentation-only leaf,
not another decision, permission, or recovery orchestrator.

A composed primitive returns values/references to the caller's existing record.
Report owners preserve required evidence/traceability and exact consumer formats;
validators inspect the full relevant payload, not a shortened chat summary.
Specify inline-only versus a permitted output path in actual agent dispatches,
with accessible task/spec sections, workspace/revision, relevant constraints,
return contract, and resume point. Preserve source-specific artifact locations
and user-only invocation boundaries; saving a report is not invoking
`session-handoff`.

Treat default assistant-output changes as potential compatibility changes even
when a CLI/schema stays stable. Update affected callers/examples/evaluations and
version the actual change; do not weaken validators or add a new renderer just
to support brief human delivery. Measure actual chat and artifacts, not the
agent's claimed concision.

## Ground the skill in real expertise

The top failure mode is a skill synthesized from generic knowledge — it produces
vague filler ("handle errors appropriately"). Feed the creation process real
material: internal docs, runbooks, API specs, code review comments, git history,
past failure cases, transcripts of tasks done by hand. Extract the reusable
pattern: steps that worked, corrections the human made, input/output formats,
context the agent could not have known.

## Spend context wisely

The SKILL.md body competes for attention with the conversation, system prompt,
and other skills. For every sentence ask: "Would the agent get this wrong
without it?" If no — cut. Do not explain what a PDF is or how HTTP works. Aim
for moderate detail: concise stepwise guidance plus one working example beats
exhaustive documentation.

## Scope coherent units

A skill should encapsulate one coherent unit of work, like a well-designed
function. Too narrow → multiple skills must load for one task (overhead,
conflicting instructions). Too broad → imprecise triggering. If a skill needs
another skill to be useful, consider merging; if its description cannot say
when it applies in two sentences, consider splitting.

## Calibrate degrees of freedom per part

- **High freedom** (prose guidance): multiple valid approaches, context-dependent
  decisions. Explain *why* — reasoning-based instructions ("Do X because Y
  causes Z") are followed more reliably than rigid ALWAYS/NEVER rules.
- **Medium freedom** (pseudocode, parameterized scripts): a preferred pattern
  exists with acceptable variation.
- **Low freedom** (exact commands/scripts): fragile operations where consistency
  is critical. "Run exactly this; do not modify."

## Descriptions that trigger

The description is the only thing loaded at discovery time.

- Use imperative framing: "Use this skill when..." rather than "This skill does..."
- Describe user intent, not internal mechanics.
- Be pushy: include cases where the user doesn't name the domain ("even if they
  don't mention CSV"). List synonyms and task verbs users actually type.
- A few sentences; hard limit 1024 chars.
- Boundary clauses prevent false triggers: state what the skill does NOT do when
  adjacent skills exist.

Bad → good:

```yaml
# Bad
description: Helps with PDFs.
# Good
description: Extracts text and tables from PDF files, fills forms, merges PDFs.
  Use when working with PDF documents or when the user mentions PDFs, forms, or
  document extraction.
```

## Instruction patterns (use what fits)

- **Gotchas section**: concrete environment-specific traps with their fixes —
  the highest-value content in most skills. Keep in SKILL.md (agent may not
  recognize when to load an external gotchas file).
- **Templates**: for fixed output formats, give a concrete template, not prose
  describing the format. Short templates inline; long ones in `assets/`.
- **Checklists**: `- [ ]` step lists for multi-step workflows with dependencies.
- **Validation loops**: do work → run a validator script → fix → repeat until
  clean. Include this pattern whenever a checkable output exists.
- **Plan-validate-execute**: for batch/destructive operations, produce an
  intermediate plan file, validate it against a source of truth with a script,
  then execute. Error messages should name what was expected vs received.
- **Operational, not aspirational**: name the action the agent must take
  ("search every caller of the function you change"), not an attitude
  ("trace thoroughly"). Measured on root-cause fixes, only the action changed
  behavior.
- **Defaults, not menus**: pick one default tool/approach, mention alternatives
  in one subordinate sentence.

## Progressive disclosure structure

When SKILL.md approaches 500 lines: keep the core workflow + selection guidance
in SKILL.md, move variant/domain-specific detail into `references/` files
(one per domain, framework, or provider), and link each from SKILL.md with its
trigger condition ("Read `references/api-errors.md` if the API returns non-200").
A bare "see references/ for details" is a defect. All reference files link
directly from SKILL.md — one level deep, no chains.

## Bundled scripts

Bundle a script when the same logic would otherwise be rewritten each run, or
when deterministic reliability matters. Requirements for agent-facing scripts:

- Non-interactive — input only via flags/env/stdin; never prompt.
- `--help` with concise usage and examples (it enters the agent's context).
- Errors that say what went wrong, what was expected, what to try.
- Structured output (JSON/CSV) on stdout; diagnostics on stderr.
- Self-contained: prefer PEP 723 inline dependencies (`uv run script.py`) or
  one-off tools via `uvx`/`npx` with pinned versions.
- Idempotent, safe defaults, meaningful exit codes, `--dry-run` for destructive
  operations, bounded output size (`--output` file or pagination for large data).

State runtime prerequisites in SKILL.md; use the `compatibility` frontmatter
field for hard environment requirements. Assess a helper's actual effects with
`workflow-authorization`: static lint is inspection, requested scaffolding and
manifest generation are local artifact work, and tests/evaluations, installs,
packaging, and external writes retain their applicable operation permissions.
Reuse matching grants; a script filename alone is not a new approval boundary.

## What never belongs in a skill

README.md, CHANGELOG.md, installation guides, process notes about how the skill
was built. Only what helps the agent do the job.
