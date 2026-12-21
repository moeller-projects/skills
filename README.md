# Agent skills

Reusable instructions for coding agents. Each skill's `SKILL.md` describes when to use it and how to work; supporting rules, references, examples, scripts, and checks live alongside it.

## Get started

1. Install a skill and the model-invoked primitives it requires:
   `python scripts/install.py --dest <your skills directory> --skill <name>`.
   It is a dry run until you add `--apply`; `--harness pi` also adds
   `disable-model-invocation: true` to user-invoked skills. Copying a skill
   directory by hand still works.
2. Open the installed `SKILL.md` and use its `description` to decide when it
   applies. Follow its workflow and consult linked files relative to that skill
   directory.
3. Keep the whole directory together: some skills use `rules/`, `references/`,
   `assets/`, or `scripts/` in addition to `SKILL.md`.

`catalog.json` explicitly declares the model-invoked primitives each skill
composes. Generated `metadata.json` `requires` lists drive the installer's
transitive closure; prose wording does not control installation. Recommendations
and upstream/downstream handoffs are not required dependencies. User-invoked
recommendations remain the human's decision. Tool names and `allowed-tools`
support differ between harnesses: map supported capabilities at installation,
and do not turn a read-only declaration into permission to edit or execute.
Workflow authorization gates still apply.

## Skill catalog

<!-- generated:skill-catalog -->
| Skill | Use it for |
| --- | --- |
| [azure-devops](skills/azure-devops/) | Resolve and fetch Azure DevOps work items and PR artifacts without routine identity confirmations; preserve explicit dry-run, approval, and validation gates for writes. |
| [concise-output](skills/concise-output/) | Separate brief human delivery from complete domain records, preserving exact data contracts and material gaps. |
| [task-planning](skills/task-planning/) | Break work into atomic, shippable tasks with explicit dependencies, critical path, estimates, and definitions of done. |
| [plan-execution](skills/plan-execution/) | Execute a confirmed plan to completion with per-task proof, review gates, and ledgered rulings. |
| [technical-writing](skills/technical-writing/) | Create accurate technical docs, READMEs, AGENTS.md files, and developer guides with clear structure. |
| [ste-clarity](skills/ste-clarity/) | Rewrite and lint technical English with ASD-STE100-inspired clarity rules. |
| [operations](skills/operations/) | Plan safer delivery across CI/CD, containers, Kubernetes, reliability, threat modeling, and rollback decisions. |
| [codebase-onboarding](skills/codebase-onboarding/) | Map repository architecture, entry points, conventions, hotspots, and onboarding artifacts for fast execution. |
| [spec-writing](skills/spec-writing/) | Turn requests or azure-devops handoffs into structured, version-aware specs with risk tiers, acceptance criteria, policy gates, and optional OpenSpec proposal output. |
| [test-strategy](skills/test-strategy/) | Plan resilient test coverage by selecting levels, cases, and flake-risk remedies; route test writing and behavior implementation to test-driven-development. |
| [discovery](skills/discovery/) | Investigate unclear problems, pressure-test assumptions, and compare tradeoffs; compose clarify-change for human decisions. |
| [incident-response](skills/incident-response/) | Respond to live production incidents with mitigation-first triage, disciplined timelines, clear comms, and durable follow-ups. |
| [pr-review](skills/pr-review/) | Review pull requests and changesets against the diff, deliver actionable author-facing findings, and issue a clear verdict. |
| [review-response](skills/review-response/) | Verify feedback, clarify unresolved intent, and handle authorized independent items without repeated checkpoints. |
| [respond-to-pr-comments](skills/respond-to-pr-comments/) | Resolve PR feedback continuously within scope, clarify dependent ambiguity, and approve exact push/reply actions together with per-thread freshness checks. |
| [skill-forge](skills/skill-forge/) | Create and refactor skills with explicit composition, shared decision/permission primitives, static validation, and authorized behavioral evaluation. |
| [debugging](skills/debugging/) | Find and verify root causes of local development failures through deterministic reproduction and evidence. |
| [gh-stack](skills/gh-stack/) | Create, maintain, and merge stacked pull requests with the gh stack CLI extension. |
| [git-worktrees](skills/git-worktrees/) | Establish an isolated, verified-clean workspace before starting implementation work. |
| [branch-integration](skills/branch-integration/) | Honor the selected integration path, distinguish Git outcomes from verification, and preserve safe cleanup boundaries. |
| [test-driven-development](skills/test-driven-development/) | Drive behavior implementation with a failing test first, then minimal passing code and refactoring; use for feature, bugfix, and behavior-change tests. |
| [verification-before-completion](skills/verification-before-completion/) | Ground completion claims in applicable observed evidence, with automatic checks and honest unverified status when proof is unavailable. |
| [pr-body](skills/pr-body/) | Write PR bodies with the smallest clarifying visual, before/after evidence, and an honest call on what merging risks, including explicit verification gaps when proof is not authorized. |
| [session-handoff](skills/session-handoff/) | Create a portable handoff document that lets a fresh agent or colleague continue work with its state, decisions, next action, and references. |
| [session-retro](skills/session-retro/) | Turn a completed session's observed failures into improvements to the agent environment—navigation, checks, standards, tooling, and steering. |
| [domain-modeling](skills/domain-modeling/) | Keep the project's shared language sharp; propose glossary terms and ADRs, and mutate artifacts only when explicitly requested. |
| [codebase-design](skills/codebase-design/) | Design deep modules — small interfaces over real behavior, at clean seams, testable through the interface. |
| [prototype](skills/prototype/) | Answer one design question with throwaway code; distinguish observed results from unrun experiments and separately scoped design capture. |
| [research](skills/research/) | Investigate primary sources, return cited findings, and create a report only within the requested artifact scope. |
| [setup-wizard](skills/setup-wizard/) | Turn human-only procedures into interactive bash wizards with captured values and confirmation gates. |
| [decision-mapping](skills/decision-mapping/) | Chart a large, uncertain effort as a decision map, resolve open questions, and hand off a clear route to specification. |
| [guided-learning](skills/guided-learning/) | Teach a topic across sessions with a stateful workspace of lessons, references, practice, and learning records. |
| [implement-workitem](skills/implement-workitem/) | Implement a work item straight through aligned local work and automatic reviews, preserving scoped authorization, one publication approval, and official OpenSpec gates. |
| [daily-work-review](skills/daily-work-review/) | Review a selected Toggl/Azure activity window and safely propose updates to existing Toggl descriptions. |
| [toggl-track](skills/toggl-track/) | Manage Toggl Track data, reports, and webhook subscriptions through its APIs. |
| [clarify-change](skills/clarify-change/) | Resolve genuine user decisions with examples and a recommendation, then return to the authorized workflow without redundant confirmation. |
| [git-stack](skills/git-stack/) | Stacked branches on Azure DevOps and plain git servers, reviewed layer by layer and landed together through one PR. |
| [codebase-audit](skills/codebase-audit/) | Audit subsystem correctness, security, maintainability, and measured performance; return evidence-backed findings without applying fixes. |
| [git-planning](skills/git-planning/) | Plan safe, disciplined Git history, branching, commit, rebase, recovery, and stacked PR operations. |
| [review-workitem-change](skills/review-workitem-change/) | Review an Azure DevOps PR or pre-PR branch with complete requirement/acceptance-criterion alignment, spec/OpenSpec scope checks, verified diff scope, and unposted comment drafts. |
| [stack-design](skills/stack-design/) | Plan dependency-ordered PR layers and change ownership independently of the hosting tool. |
| [work-item-alignment](skills/work-item-alignment/) | Preserve authoritative work-item scope, bidirectional traceability, current source evidence, and honest per-criterion fulfillment. |
| [workflow-authorization](skills/workflow-authorization/) | Reuse existing permission, batch missing grants, and stop only at real decision or side-effect boundaries. |
| [skill-routing](skills/skill-routing/) | Resolve a capability to an available skill without executing it, guessing missing context, or chaining user workflows. |
<!-- /generated:skill-catalog -->

## Invocation classes

Skills come in two classes, recorded as `invocation` in each skill's `metadata`:

- **Model-invoked** (the default) — the agent reaches for them autonomously when the task fits. Their descriptions carry the triggering burden.
- **User-invoked** — orchestrators that fire only when you name them: `implement-workitem`, `review-workitem-change`, `respond-to-pr-comments`, `daily-work-review`, `session-handoff`, `session-retro`, `decision-mapping`, `guided-learning`. User-invoked skills compose model-invoked ones, never each other.

`clarify-change` is model-invoked: a workflow uses it automatically for a genuine
remaining user decision, then resumes already-authorized work. Facts are looked
up first; ordinary technical choices do not create an interview.
`workflow-authorization` reuses matching permissions and groups missing grants
without weakening test/build/restore, destructive, production, or publication
boundaries. Internal reviews and evidence checks do not require extra approvals.

`skill-routing` replaces the retired human-facing router with an internal
capability lookup. It selects among installed providers using facts such as forge
and review scope, then returns the skill and invocation class. It never starts a
workflow or grants permission. Mappings live once in `catalog.json` and compile
into its bundled registry; optional candidates are not installed automatically.
Known safety and verification primitives remain explicit dependencies.

After an invocation change, reinstall the affected skill and dependencies. For
Pi, replacing the installed `clarify-change` with the current source removes its
old `disable-model-invocation: true` overlay; editing this repository alone does
not change installed copies. The installer's `--force` refreshes explicitly
selected existing destinations. After reviewing local customizations, separately
remove retired renamed directories from your installation so both names do not
remain active; the installer does not silently delete unrelated destinations.

## Renames

| Original | Production |
| --- | --- |
| `thinking-engine` | `discovery` |
| `spec-engine` | `spec-writing` |
| `delivery-engine` | `task-planning` |
| `repo-engine` | `codebase-onboarding` |
| `code-quality-engine` | `codebase-audit` |
| `code-review` | `codebase-audit` |
| `git-workflow` | `git-planning` |
| `review-pr-branch` | `review-workitem-change` |
| `ask-lukas` | `skill-routing` (model-invoked resolver; not a user workflow) |
| `test-engine` | `test-strategy` |
| `doc-engine` | `technical-writing` |
| `ops-engine` | `operations` |
| `ado-gateway` | `azure-devops` |
| `bluf` | `concise-output` |
| `scrutineer` | `pr-review` |
| `safety-car` | `incident-response` |

## Validation runners

<!-- generated:readme-validation-runners -->
Skills with `tests/run-validation.py` (15 of 44):

`azure-devops`, `codebase-audit`, `codebase-onboarding`, `debugging`, `discovery`, `git-planning`, `incident-response`, `operations`, `pr-review`, `skill-forge`, `skill-routing`, `spec-writing`, `task-planning`, `technical-writing`, `test-strategy`.

Skills without a runner (29): `branch-integration`, `clarify-change`, `codebase-design`, `concise-output`, `daily-work-review`, `decision-mapping`, `domain-modeling`, `gh-stack`, `git-stack`, `git-worktrees`, `guided-learning`, `implement-workitem`, `plan-execution`, `pr-body`, `prototype`, `research`, `respond-to-pr-comments`, `review-response`, `review-workitem-change`, `session-handoff`, `session-retro`, `setup-wizard`, `stack-design`, `ste-clarity`, `test-driven-development`, `toggl-track`, `verification-before-completion`, `work-item-alignment`, `workflow-authorization`.
<!-- /generated:readme-validation-runners -->

Execute a runner only when test execution is explicitly authorized. Restore, build, and packaging remain independently gated. There is no repository-wide build or test command in this tree.

## Contributing

See [AGENTS.md](AGENTS.md) for the skill layout, version rules, and change workflow.

For ordinary static checks, run
`python skills/skill-forge/scripts/validate_skill.py skills/<name> --strict --json`.
It checks frontmatter, synchronized manifests, and resource discovery; a clean
report does not prove behavioral correctness. Skill Forge's test runner accepts
`--include-packaging` only with separate packaging authorization and uses
disposable archives.

For prompt-level checks, [Skill Routing](skills/skill-routing/SKILL.md#resources)
preserves fresh-context catalog activation and workflow-decision cases alongside
capability-selection cases and a captured-result checker. These catalog-wide
regressions do not require every skill to be registered as a routing capability. Run those only with evaluation/test authorization. Inspect actual model
rationales as well as expected fields; decision evaluations do not exercise live
Git, production, or Azure DevOps actions.

## License

[MIT](LICENSE).
