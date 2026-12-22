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
is user-invoked. Its visibility in the initial list depends on harness settings.

## Compose, don't duplicate

Keep universal behavior in the working agreement. Give each reusable domain method one owner. When two skills
need the same guidance, extract the primitive and link it by name from both
(Handoffs or an inline "call X" line). A skill that mostly forwards to one or two
primitives is a thin wrapper: say so in one line instead of copying content.

Declare required model skills in `catalog.json` under `requires`. Name optional external integrations as `skill://<name>` and list them under `optional`. Keep recommendations and user workflows out of installation dependencies. Regenerate manifests after edits.

## Separate payload from delivery

Keep the complete domain output with its caller, including exact formats and evidence.

A composed primitive returns values/references to the caller's existing record.
Report owners preserve required evidence/traceability and exact consumer formats;
validators inspect the full relevant payload, not a shortened chat summary.
Specify inline-only versus a permitted output path in actual agent dispatches,
with accessible task/spec sections, workspace/revision, relevant constraints,
return contract, and resume point. Preserve source-specific artifact locations
and user-only invocation boundaries. Saving a report does not authorize
starting `session-handoff`.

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

Choose an informative skill name. Some harnesses list only names and paths by default. Others include descriptions within a shared budget. Put activation terms and a boundary in the description.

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
  clean. Use this for reliable mechanical checks. Keep judgment and examples in manual checklists.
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

Optimize what an agent needs for a particular task. Keep mandatory safety boundaries, the core procedure and output requirements in `SKILL.md`. Move specialized constraints to `rules/`, longer procedures to `references/` and worked examples to `assets/`. Name every resource directly in `SKILL.md` with the condition that makes it useful.

Trace a routine case, a difficult case and a recovery. Count the entrypoints and files each path needs. If every case opens several files to learn the same rule, consolidate it. If only a Kubernetes deployment needs probe details, give the rule that exact condition. Avoid blanket instructions to read a whole directory. A large optional reference by itself adds no text to the skill listing.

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
field for hard environment requirements. Explain any external or destructive effects and how to preview them.

## What never belongs in a skill

README.md, CHANGELOG.md, installation guides, process notes about how the skill
was built. Only what helps the agent do the job.
