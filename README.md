# Agent skills

Reusable instructions for coding agents. Each skill's `SKILL.md` describes when to use it and how to work; supporting rules, references, examples, scripts, and checks live alongside it.

## Get started

1. Review the [working agreement](AGENTS.md#working-agreement). To reuse it elsewhere, copy that block into the instructions your harness loads for every task. Keep the four linked guides accessible by copying [rules](rules/) and [references](references/) beside those instructions or by pointing the links at this checkout. Load each guide only for the situation named in the block. Configure tool permissions for hard limits on external or destructive effects. The installer leaves personal instructions and permissions alone.
2. Preview an installation. For example, run `python scripts/install.py --dest <skills-directory> --skill plan-workitem --harness codex`. Repeat `--skill` to select more skills or omit it to install all. Add `--apply` to write the files.
3. Choose the harness explicitly for user-only workflows. Pi and [Claude Code](https://code.claude.com/docs/en/skills) receive `disable-model-invocation: true`. [Codex](https://developers.openai.com/codex/skills/) receives `policy.allow_implicit_invocation: false` in `agents/openai.yaml`. The default `generic` preserves portable source files and cannot enforce explicit invocation.
4. The installer skips identical copies. Use `--upgrade` for existing installations. Review and back up local changes before using `--force` to replace an explicitly named skill. Dependencies stay protected unless named too.

`catalog.json` declares required model skills and optional external integrations. Generated manifests drive the installation of required dependencies. Optional tools and neighboring handoffs stay outside the install. Keep each skill directory intact.

### Upgrade an installation

Preview the full upgrade, check the destination, conflicts and retired skills, then repeat with `--apply`. Substitute your own skills directory and harness. Use `--skill NAME` to upgrade just one skill and its dependencies. Without `--harness`, an upgrade tries to reuse the selected skills' installed harness. Older Pi and Claude Code overlays are identical. Specify the harness explicitly for copies that lack settings.

```sh
python scripts/install.py --dest ~/.pi/agent/skills --harness pi --upgrade
python scripts/install.py --dest ~/.pi/agent/skills --harness pi --upgrade --apply
```

Each installed skill stores SHA-256 hashes of its installed files in `.moeller-skills-install.json`, including harness settings. The first upgrade recognizes unedited copies of `8da1219` and `5be7cd1` using [release fingerprints](scripts/legacy-installs.json). It also recognizes copies of `8da1219` without generated manifests. Identical copies without a record get one on apply. Unknown versions or local edits, additions and deletions block the whole batch before writing. Preserve your changes and compare them with the updated skill before replacing any conflicting copy.

Retired skills stay on disk and may still activate. Check the reported list, preserve customizations and move those directories outside the tool's skill search path. In particular, the retired `workflow-authorization` can still require approval for local tests. The installer reminds you to install the working agreement separately. JSON output includes `retired`, `reminder` and per-skill `conflicts`.

## Skill catalog

<!-- generated:skill-catalog -->
| Skill | Use it for |
| --- | --- |
| [azure-devops](skills/azure-devops/) | Resolve and fetch Azure DevOps artifacts; create approved artifacts and change PR thread status through guarded, dry-run-first writes. |
| [task-planning](skills/task-planning/) | Break work into atomic, shippable tasks with explicit dependencies, critical path, estimates, and definitions of done. |
| [plan-execution](skills/plan-execution/) | Execute a confirmed plan to completion with per-task proof, review gates, and ledgered rulings. |
| [technical-writing](skills/technical-writing/) | Create accurate technical docs, READMEs, AGENTS.md files, and developer guides with clear structure. |
| [ste-clarity](skills/ste-clarity/) | Rewrite and lint technical English with ASD-STE100-inspired clarity rules. |
| [operations](skills/operations/) | Plan safer delivery across CI/CD, containers, Kubernetes, reliability, threat modeling, and rollback decisions. |
| [codebase-onboarding](skills/codebase-onboarding/) | Map repository architecture, entry points, conventions, hotspots, and onboarding artifacts for fast execution. |
| [spec-writing](skills/spec-writing/) | Turn requests or azure-devops handoffs into structured, version-aware specs with risk tiers, acceptance criteria, policy gates, and optional OpenSpec proposal output. |
| [test-strategy](skills/test-strategy/) | Plan resilient test coverage by selecting levels, cases, and flake-risk remedies; route test writing and behavior implementation to test-driven-development. |
| [discovery](skills/discovery/) | Investigate unclear problems, pressure-test assumptions, and compare tradeoffs. |
| [incident-response](skills/incident-response/) | Respond to live production incidents with mitigation-first triage, disciplined timelines, clear comms, and durable follow-ups. |
| [pr-review](skills/pr-review/) | Review pull requests and changesets against the diff, deliver actionable author-facing findings, and issue a clear verdict. |
| [review-response](skills/review-response/) | Assess review findings for correctness, likelihood, impact, and PR versus follow-up scope before acting. |
| [respond-to-pr-comments](skills/respond-to-pr-comments/) | Triage PR feedback or apply fixes, preview pushes/replies/status changes together, and recover partial publication without duplicate replies. |
| [skill-forge](skills/skill-forge/) | Create, refactor and validate skills with explicit dependencies and behavioral evaluations. |
| [debugging](skills/debugging/) | Find and verify root causes of local development failures through deterministic reproduction and evidence. |
| [gh-stack](skills/gh-stack/) | Create, maintain, and merge stacked pull requests with the gh stack CLI extension. |
| [git-worktrees](skills/git-worktrees/) | Establish an isolated, verified-clean workspace before starting implementation work. |
| [branch-integration](skills/branch-integration/) | Honor the selected integration path, distinguish Git outcomes from verification, and preserve safe cleanup boundaries. |
| [test-driven-development](skills/test-driven-development/) | Drive behavior implementation with a failing test first, then minimal passing code and refactoring; use for feature, bugfix, and behavior-change tests. |
| [pr-body](skills/pr-body/) | Write PR bodies with the smallest clarifying visual, before/after evidence, and an honest call on what merging risks, including gaps in verification. |
| [session-handoff](skills/session-handoff/) | Create a portable handoff document that lets a fresh agent or colleague continue work with its state, decisions, next action, and references. |
| [session-retro](skills/session-retro/) | Turn a completed session's observed failures into improvements to the agent environment—navigation, checks, standards, tooling, and steering. |
| [domain-modeling](skills/domain-modeling/) | Keep the project's shared language sharp; propose glossary terms and ADRs, and mutate artifacts only when explicitly requested. |
| [codebase-design](skills/codebase-design/) | Design deep modules — small interfaces over real behavior, at clean seams, testable through the interface. |
| [prototype](skills/prototype/) | Answer one design question with throwaway code; distinguish observed results from unrun experiments and separately scoped design capture. |
| [research](skills/research/) | Investigate primary sources, return cited findings, and create a report only within the requested artifact scope. |
| [setup-wizard](skills/setup-wizard/) | Turn human-only procedures into interactive bash wizards with captured values and confirmation gates. |
| [decision-mapping](skills/decision-mapping/) | Chart a large, uncertain effort as a decision map, resolve open questions, and hand off a clear route to specification. |
| [guided-learning](skills/guided-learning/) | Teach a topic across sessions with a stateful workspace of lessons, references, practice, and learning records. |
| [daily-work-review](skills/daily-work-review/) | Review a selected Toggl/Azure activity window and safely propose updates to existing Toggl descriptions. |
| [toggl-track](skills/toggl-track/) | Manage Toggl Track data, reports, and webhook subscriptions through its APIs. |
| [git-stack](skills/git-stack/) | Stacked branches on Azure DevOps and plain git servers, reviewed layer by layer and landed together through one PR. |
| [codebase-audit](skills/codebase-audit/) | Audit subsystem correctness, security, maintainability, and measured performance; return evidence-backed findings without applying fixes. |
| [git-planning](skills/git-planning/) | Plan safe, disciplined Git history, branching, commit, rebase, recovery, and stacked PR operations. |
| [review-workitem-change](skills/review-workitem-change/) | Review an Azure DevOps PR or pre-PR branch with complete requirement/acceptance-criterion alignment, spec/OpenSpec scope checks, verified diff scope, and unposted comment drafts. |
| [stack-design](skills/stack-design/) | Plan dependency-ordered PR layers and change ownership independently of the hosting tool. |
| [work-item-alignment](skills/work-item-alignment/) | Preserve authoritative work-item scope, bidirectional traceability, current source evidence, and honest per-criterion fulfillment. |
| [build-workitem](skills/build-workitem/) | Implement the recorded task graph, check each slice, commit and record final review and OpenSpec state. |
| [plan-workitem](skills/plan-workitem/) | Fetch and reconcile a work item, select a workspace, then write the spec, task graph and ledger. |
| [publish-workitem](skills/publish-workitem/) | Verify a reviewed branch, preview the exact push and PR actions, then publish and check the remote result. |
| [interview-me](skills/interview-me/) | Resolve open decisions in a read-only interview with concrete examples and a recommendation for each question. |
<!-- /generated:skill-catalog -->

## Reading a skill

Start at the skill's `SKILL.md`. Follow the links that match the task. For example, [test strategy](skills/test-strategy/SKILL.md) covers the common planning steps. Open [E2E stability](skills/test-strategy/rules/e2e-stability.md) for a browser test or [flaky test reduction](skills/test-strategy/rules/flaky-test-reduction.md) for a failure that comes and goes. The [manual checklist](skills/test-strategy/tests/validation-checklist.md) is for reviewing a plan for release gaps.

## Invocation classes

Model-invoked skills apply when their descriptions match the task. User-invoked workflows start only by name. A workflow can use model skills and recommend the next user command. It never starts another user workflow.

### Ask for an interview

For a focused interview, try `$interview-me Help me decide who can export customer data.` The agent asks one question at a time, illustrates the options, recommends one and waits. It ends with a summary in chat. Routine questions during other work still follow the working agreement.

[interview-me](skills/interview-me/SKILL.md) installs on its own. A single decision needs only the entrypoint. [Linked decisions](skills/interview-me/references/linked-decisions.md) and [conflicting sources](skills/interview-me/rules/source-conflicts.md) each have a separate guide. If you have the old `clarify-change` installed, preserve any customizations and retire that copy separately. It can still start automatically.

### Azure work items

Run each command separately, in the same workspace or with an explicit ledger path. The default record is `.lukas/ledger-<id>.md`.

1. [plan-workitem](skills/plan-workitem/) fetches the ticket, resolves scope and writes the spec and tasks. A new branch starts from `origin/dev` unless specified.
2. [build-workitem](skills/build-workitem/) resumes the plan, runs the checks and reviews, and commits the work locally.
3. [publish-workitem](skills/publish-workitem/) verifies the reviewed revision, previews the push and linked draft PR, and checks the published result after approval.

These commands replace `implement-workitem`. Retire its installed copy after preserving customizations. Also review old installations of `skill-routing`, `workflow-authorization`, `concise-output` and `verification-before-completion`. The installer never removes retired skills automatically. For a dependent stack, choose `gh-stack` on GitHub with stacked PR support and `git-stack` otherwise.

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
Skills with `tests/run-validation.py` (6 of 42):

`azure-devops`, `git-planning`, `pr-review`, `publish-workitem`, `skill-forge`, `toggl-track`.

Skills without a runner (36): `branch-integration`, `build-workitem`, `codebase-audit`, `codebase-design`, `codebase-onboarding`, `daily-work-review`, `debugging`, `decision-mapping`, `discovery`, `domain-modeling`, `gh-stack`, `git-stack`, `git-worktrees`, `guided-learning`, `incident-response`, `interview-me`, `operations`, `plan-execution`, `plan-workitem`, `pr-body`, `prototype`, `research`, `respond-to-pr-comments`, `review-response`, `review-workitem-change`, `session-handoff`, `session-retro`, `setup-wizard`, `spec-writing`, `stack-design`, `ste-clarity`, `task-planning`, `technical-writing`, `test-driven-development`, `test-strategy`, `work-item-alignment`.
<!-- /generated:readme-validation-runners -->

[CI](.github/workflows/validate.yml) checks generated files, lints with PyYAML and the fallback parser, loads every skill with Pi 1.10.0 and runs the bundled offline checks on pushes and pull requests. Run a specific suite with `python skills/<name>/tests/run-validation.py`. Packaging checks in `skill-forge` use the optional `--include-packaging` flag.

## Contributing

See [AGENTS.md](AGENTS.md) for the skill layout, version rules and change workflow. Use `python skills/skill-forge/scripts/validate_skill.py skills/<name> --strict` for one skill and `python skills/skill-forge/scripts/repo_lint.py` for the repository.

The [trigger evaluation](evals/trigger-results.md) measures first-turn skill opens in 360 isolated Pi sessions. It covers [ten requests and ten near-misses](evals/triggers.json). See the report for the captures, scoring commands and limits. `python scripts/check-triggers.py` without captures reproduces the [revised word-overlap check](evals/revised.txt). Add `--ref 8da1219` for the [original](evals/baseline.txt). CI runs the real loader and leaves both this diagnostic and live model calls out.

For [workflow cases](evals/evals.json), supply the prompt, relevant skills and response vocabulary without expected answers. Grade captured decisions with `python scripts/validate-evaluations.py <responses.json>` using an array of `{"id": "...", "response": {...}}`. Inspect actual effects separately. [Decision](evals/decisions.json) and [delivery](evals/delivery.json) scenarios have manual rubrics.

## License

[MIT](LICENSE).
