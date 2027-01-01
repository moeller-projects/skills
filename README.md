# Agent skills

Reusable instructions for coding agents. Each skill's `SKILL.md` describes when to use it and how to work; supporting rules, references, examples, scripts, and checks live alongside it.

## Get started

Install all 45 skills for Pi with [skills](https://github.com/vercel-labs/skills). Replace `pi` with `claude-code` or `codex` for those agents. Omit `--global` for a project installation.

```sh
npx skills add moeller-projects/skills --skill '*' --agent pi --global
```

For servers and containers, install just [core](#core). Its 31 skills include ten workflows you start by name and all 21 model skills they require. The full installation adds 14 [specialist skills](#specialist), including `reconcile-toggl`.

```sh
npx skills add https://github.com/moeller-projects/skills/tree/main/skills/core --skill '*' --agent pi --global --yes
```

To preview the catalog, run `npx skills add moeller-projects/skills --list`. If you select individual skills, include their required skills from [catalog.json](catalog.json). The `optional` entries identify separate integrations.

The 11 user-invoked workflows ship with `disable-model-invocation: true` for Pi and [Claude Code](https://code.claude.com/docs/en/skills), and `policy.allow_implicit_invocation: false` in `agents/openai.yaml` for [Codex](https://developers.openai.com/codex/skills/).

To use the [working agreement](AGENTS.md#working-agreement) across projects, copy that section into your agent's global instructions. Place [rules](rules/) and [references](references/) beside them so the four linked guides remain accessible. Configure tool permissions separately.

### Upgrade an installation

Back up any local edits, then update the skills installed globally with `npx skills`.

```sh
npx skills update --global
```

For a project installation, run `npx skills update` in the project. Review installed names with `npx skills list --global` and remove retired skills with `npx skills remove <name> --global`.

## Skill catalog

<!-- generated:skill-catalog -->
### Core

| Skill | Started by | Use it for |
| --- | --- | --- |
| [plan-workitem](skills/core/plan-workitem/) | You | Fetch and reconcile a work item, select a workspace, write the spec, task graph and ledger, then review them against the item. |
| [build-workitem](skills/core/build-workitem/) | You | Implement the recorded task graph, check each slice, commit and record final review and OpenSpec state. |
| [publish-workitem](skills/core/publish-workitem/) | You | Verify a reviewed branch, preview the exact push and PR actions, then publish and check the remote result. |
| [review-workitem-change](skills/core/review-workitem-change/) | You | Review an Azure DevOps PR or pre-PR branch with complete requirement/acceptance-criterion alignment, spec/OpenSpec scope checks, verified diff scope, and unposted comment drafts. |
| [respond-to-pr-comments](skills/core/respond-to-pr-comments/) | You | Triage PR feedback or apply fixes, preview pushes/replies/status changes together, and recover partial publication without duplicate replies. |
| [daily-work-review](skills/core/daily-work-review/) | You | Review a selected Toggl/Azure activity window and safely propose updates to existing Toggl descriptions. |
| [interview-me](skills/core/interview-me/) | You | Resolve open decisions in a read-only interview with concrete examples and a recommendation for each question. |
| [decision-mapping](skills/core/decision-mapping/) | You | Chart a large, uncertain effort as a decision map, resolve open questions, and hand off a clear route to specification. |
| [guided-learning](skills/core/guided-learning/) | You | Teach a topic across sessions with a stateful workspace of lessons, references, practice, and learning records. |
| [session-handoff](skills/core/session-handoff/) | You | Create a portable handoff document that lets a fresh agent or colleague continue work with its state, decisions, next action, and references. |
| [azure-devops](skills/core/azure-devops/) | Model | Resolve and fetch Azure DevOps artifacts; create approved artifacts, update a PR's description or work-item link and change PR thread status through guarded, dry-run-first writes. |
| [codebase-design](skills/core/codebase-design/) | Model | Design deep modules — small interfaces over real behavior, at clean seams, testable through the interface. |
| [debugging](skills/core/debugging/) | Model | Find and verify root causes of local development failures through deterministic reproduction and evidence. |
| [discovery](skills/core/discovery/) | Model | Investigate unclear problems, pressure-test assumptions, and compare tradeoffs. |
| [domain-modeling](skills/core/domain-modeling/) | Model | Keep the project's shared language sharp; propose glossary terms and ADRs, and mutate artifacts only when explicitly requested. |
| [git-planning](skills/core/git-planning/) | Model | Plan safe, disciplined Git history, branching, commit, rebase, recovery, and stacked PR operations. |
| [git-worktrees](skills/core/git-worktrees/) | Model | Establish an isolated, verified-clean workspace before starting implementation work. |
| [plan-execution](skills/core/plan-execution/) | Model | Execute a confirmed plan to completion with per-task proof, review gates, and ledgered rulings. |
| [pr-body](skills/core/pr-body/) | Model | Write PR bodies with the smallest clarifying visual, before/after evidence, and an honest call on what merging risks, including gaps in verification. |
| [pr-review](skills/core/pr-review/) | Model | Review pull requests and changesets against the diff, deliver actionable author-facing findings, and issue a clear verdict. |
| [prototype](skills/core/prototype/) | Model | Answer one design question with throwaway code; distinguish observed results from unrun experiments and separately scoped design capture. |
| [research](skills/core/research/) | Model | Investigate primary sources, return cited findings, and create a report only within the requested artifact scope. |
| [review-response](skills/core/review-response/) | Model | Assess review findings for correctness, likelihood, impact, and PR versus follow-up scope before acting. |
| [spec-writing](skills/core/spec-writing/) | Model | Turn requests or azure-devops handoffs into structured, version-aware specs with risk tiers, acceptance criteria, policy gates, and optional OpenSpec proposal output. |
| [task-planning](skills/core/task-planning/) | Model | Break work into atomic, shippable tasks with explicit dependencies, critical path, estimates, and definitions of done. |
| [technical-writing](skills/core/technical-writing/) | Model | Create accurate technical docs, READMEs, AGENTS.md files, and developer guides with clear structure. |
| [test-driven-development](skills/core/test-driven-development/) | Model | Drive behavior implementation with a failing test first, then minimal passing code and refactoring; use for feature, bugfix, and behavior-change tests. |
| [test-strategy](skills/core/test-strategy/) | Model | Plan resilient test coverage by selecting levels, cases, and flake-risk remedies; route test writing and behavior implementation to test-driven-development. |
| [toggl-track](skills/core/toggl-track/) | Model | Manage Toggl Track data, reports, and webhook subscriptions through its APIs. |
| [work-item-alignment](skills/core/work-item-alignment/) | Model | Preserve authoritative work-item scope, bidirectional traceability, current source evidence, and honest per-criterion fulfillment. |
| [mvp-scope](skills/core/mvp-scope/) | Model | Decide what a spec, OpenSpec change or task plan needs, pick the simplest way to deliver it and check that the finished code stays within it. |

### Specialist

| Skill | Started by | Use it for |
| --- | --- | --- |
| [reconcile-toggl](skills/specialist/reconcile-toggl/) | You | Reconcile Toggl with Azure DevOps activity using ticket-focused entries, explicit Freshdesk IDs and reviewed splits or overlap repairs. |
| [branch-integration](skills/specialist/branch-integration/) | Model | Honor the selected integration path, distinguish Git outcomes from verification, and preserve safe cleanup boundaries. |
| [codebase-audit](skills/specialist/codebase-audit/) | Model | Audit subsystem correctness, security, maintainability, and measured performance; return evidence-backed findings without applying fixes. |
| [codebase-onboarding](skills/specialist/codebase-onboarding/) | Model | Map repository architecture, entry points, conventions, hotspots, and onboarding artifacts for fast execution. |
| [gh-stack](skills/specialist/gh-stack/) | Model | Create, maintain, and merge stacked pull requests with the gh stack CLI extension. |
| [git-stack](skills/specialist/git-stack/) | Model | Stacked branches on Azure DevOps and plain git servers, reviewed layer by layer and landed together through one PR. |
| [incident-response](skills/specialist/incident-response/) | Model | Respond to live production incidents with mitigation-first triage, disciplined timelines, clear comms, and durable follow-ups. |
| [operations](skills/specialist/operations/) | Model | Plan safer delivery across CI/CD, containers, Kubernetes, reliability, threat modeling, and rollback decisions. |
| [setup-wizard](skills/specialist/setup-wizard/) | Model | Turn human-only procedures into interactive bash wizards with captured values and confirmation gates. |
| [skill-forge](skills/specialist/skill-forge/) | Model | Create, refactor and validate skills with explicit dependencies and behavioral evaluations. |
| [stack-design](skills/specialist/stack-design/) | Model | Plan dependency-ordered PR layers and change ownership independently of the hosting tool. |
| [ste-clarity](skills/specialist/ste-clarity/) | Model | Rewrite and lint technical English with ASD-STE100-inspired clarity rules. |
| [blood-browser](skills/specialist/blood-browser/) | Model | Read, scrape, screenshot and automate web pages with a single-binary headless browser that runs page JavaScript without Chrome. |
| [bombadil-ui-testing](skills/specialist/bombadil-ui-testing/) | Model | Find UI bugs with property-based fuzzing of web and terminal UIs, including single Angular components in isolation. |
<!-- /generated:skill-catalog -->

## Reading a skill

Start at the skill's `SKILL.md`. Follow the links that match the task. For example, [test strategy](skills/core/test-strategy/SKILL.md) covers the common planning steps. Open [E2E stability](skills/core/test-strategy/rules/e2e-stability.md) for a browser test or [flaky test reduction](skills/core/test-strategy/rules/flaky-test-reduction.md) for a failure that comes and goes. The [manual checklist](skills/core/test-strategy/tests/validation-checklist.md) is for reviewing a plan for release gaps.

## Invocation classes

Model-invoked skills apply when their descriptions match the task. User-invoked workflows start only by name. A workflow can use model skills and recommend the next user command. It never starts another user workflow.

### Ask for an interview

For a focused interview, try `$interview-me Help me decide who can export customer data.` The agent asks one question at a time, illustrates the options, recommends one and waits. It ends with a summary in chat. Routine questions during other work still follow the working agreement.

[interview-me](skills/core/interview-me/SKILL.md) installs on its own. A single decision needs only the entrypoint. [Linked decisions](skills/core/interview-me/references/linked-decisions.md) and [conflicting sources](skills/core/interview-me/rules/source-conflicts.md) each have a separate guide.

### Reconcile Toggl with Azure DevOps

Try `$reconcile-toggl Review yesterday for Contoso in the Engineering workspace. My commit identity is Alex Chen <alex@example.com>. I work Mon–Fri 08:00–18:00.` The [first review](skills/specialist/reconcile-toggl/SKILL.md) covers one Berlin day and ends at the proposal. Later reviews default to the last seven completed days. Approve all changes, days or rows after reviewing the table. Identify deletions explicitly.

This specialist workflow requires [azure-devops](skills/core/azure-devops/) and [toggl-track](skills/core/toggl-track/) from core. Organization-wide discovery uses the separately installed `azure-devops-cli` skill. Azure DevOps stays read-only. The review lists inaccessible repositories and stops if a required capability is missing. See [ticket-focused drafts](skills/specialist/reconcile-toggl/references/ticket-entries.md) for typed ticket IDs, project/task choices, source-block splits and separately confirmed overlap repairs.

The skill saves private review snapshots and proposals under `~/.reconcile-toggl/<workspace>-<user>/`. Use the displayed review ID to resume. The first review stays read-only. Later changes require explicit approval and a fresh local backup. For a stand-up summary and edits to descriptions only, use [daily-work-review](skills/core/daily-work-review/).

### Azure work items

Run each command separately. The default record is `.lukas/ledger-<id>.md`. If you start a command from another checkout of the same repository, it finds the worktree that holds the record. You can also give the ledger path.

1. [plan-workitem](skills/core/plan-workitem/) fetches the ticket, resolves scope and writes the spec and tasks. It stops if the ticket states nothing that can be tested. It keeps the plan to an MVP with [mvp-scope](skills/core/mvp-scope/), checks it against the ticket and saves the result in `.lukas/plan-review-<id>.md`. A new branch starts from `origin/dev` unless specified.
2. [build-workitem](skills/core/build-workitem/) resumes the plan, runs the checks and reviews, and commits the work locally.
3. [publish-workitem](skills/core/publish-workitem/) verifies the reviewed revision, previews the push and linked draft PR, and checks the published result after approval.
4. [review-workitem-change](skills/core/review-workitem-change/) checks the PR or local branch against the ticket. For a PR it also reads the build result of the reviewed commit, which needs the PAT scope Build: Read. Its report goes next to the ledger. If it finds something, run `build-workitem` to fix it and `publish-workitem` to update the PR.

If the ticket changes or an open question gets answered, run `plan-workitem` again first. Forks aren't supported. Publication and review stop when the source and target are different repositories.

For a dependent stack, choose `gh-stack` on GitHub with stacked PR support and `git-stack` otherwise.

## Renames

| Original | Production |
| --- | --- |
| `clarify-change` | `interview-me` (user-invoked) |
| `thinking-engine` | `discovery` |
| `spec-engine` | `spec-writing` |
| `delivery-engine` | `task-planning` |
| `repo-engine` | `codebase-onboarding` |
| `code-quality-engine` | `codebase-audit` |
| `code-review` | `codebase-audit` |
| `git-workflow` | `git-planning` |
| `review-pr-branch` | `review-workitem-change` |
| `test-engine` | `test-strategy` |
| `doc-engine` | `technical-writing` |
| `ops-engine` | `operations` |
| `ado-gateway` | `azure-devops` |
| `scrutineer` | `pr-review` |
| `safety-car` | `incident-response` |

## Validation runners

<!-- generated:readme-validation-runners -->
Skills with `tests/run-validation.py` (7 of 45):

`azure-devops`, `git-planning`, `pr-review`, `publish-workitem`, `reconcile-toggl`, `skill-forge`, `toggl-track`.

Skills without a runner (38): `blood-browser`, `bombadil-ui-testing`, `branch-integration`, `build-workitem`, `codebase-audit`, `codebase-design`, `codebase-onboarding`, `daily-work-review`, `debugging`, `decision-mapping`, `discovery`, `domain-modeling`, `gh-stack`, `git-stack`, `git-worktrees`, `guided-learning`, `incident-response`, `interview-me`, `mvp-scope`, `operations`, `plan-execution`, `plan-workitem`, `pr-body`, `prototype`, `research`, `respond-to-pr-comments`, `review-response`, `review-workitem-change`, `session-handoff`, `setup-wizard`, `spec-writing`, `stack-design`, `ste-clarity`, `task-planning`, `technical-writing`, `test-driven-development`, `test-strategy`, `work-item-alignment`.
<!-- /generated:readme-validation-runners -->

[CI](.github/workflows/validate.yml) checks generated files, lints with PyYAML and the fallback parser, loads both the source and an `npx skills` installation with Pi 1.10.0 and runs the bundled offline checks on pushes and pull requests. Run a specific suite with `python skills/<group>/<name>/tests/run-validation.py`. Packaging checks in `skill-forge` use the optional `--include-packaging` flag.

## Contributing

See [AGENTS.md](AGENTS.md) for the skill layout, version rules and change workflow. Use `python skills/specialist/skill-forge/scripts/validate_skill.py skills/<group>/<name> --strict` for one skill and `python skills/specialist/skill-forge/scripts/repo_lint.py` for the repository.

The [trigger evaluation](evals/trigger-results.md) measures first-turn skill opens in 360 isolated Pi sessions. It covers [ten requests and ten near-misses](evals/triggers.json). See the report for the captures, scoring commands and limits. `python scripts/check-triggers.py` without captures reproduces the [revised word-overlap check](evals/revised.txt). Add `--ref 8da1219` for the [original](evals/baseline.txt). CI runs the real loader and leaves both this diagnostic and live model calls out.

For [workflow cases](evals/evals.json), supply the prompt, relevant skills and response vocabulary without expected answers. Grade captured decisions with `python scripts/validate-evaluations.py <responses.json>` using an array of `{"id": "...", "response": {...}}`. Inspect actual effects separately. [Decision](evals/decisions.json) and [delivery](evals/delivery.json) scenarios have manual rubrics.

## License

[MIT](LICENSE).
