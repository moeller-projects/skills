---
name: setup-wizard
description: Generate an interactive bash wizard that walks a human through steps only they can perform — provisioning infrastructure, setting up credentials or CI secrets, walking an unfamiliar third-party dashboard, or running a one-off migration or cutover. Use when a procedure blocks on human-only actions that are tedious to redo or re-explain. Do not use for steps the agent can perform itself (automate those directly instead) or for a short, fully documented procedure where a README checklist suffices.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Setup Wizard
  version: "2.0.0"
  summary: Turn human-only procedures into interactive bash wizards with captured values and confirmation gates.
  invocation: model
---

# Setup Wizard

## Purpose

Turn a manual procedure only a human can perform into an interactive bash script: it opens each URL, says exactly what to click and copy, captures values into safe stores, confirms irreversible actions, and shows progress. Wizards are for genuine human-only walls; automate agent-runnable steps only within their matching authorization, not merely because the tools exist.


## Workflow

1. **Scope the procedure from the repo, not from questions.** Inspect needed keys in `.env*`, `README`, compose files, framework config, and CI workflows without exposing secret values. For each value required by the requested procedure, list its source, target, secrecy, and stage. Generate the requested wizard when facts are clear; no scope-list confirmation is needed. Use `clarify-change` only for an unresolved material choice after inspection.
2. **Map each stage's journey** to concrete instructions a stranger could follow: which URL, what to click, where the value is shown, which variable it fills. Check current docs for unknown UI or commands; do not invent facts or ask the user to research accessible documentation.
3. **Author the requested script** within the artifact scope assessed by `workflow-authorization`, with these mechanics:
   - One `stage` function per step, in dependency order; clear the screen per stage so only the current step is visible.
   - Before writing any file secret, require the target to be both untracked and git-ignored; approval cannot waive either condition. Create it with restrictive permissions (`umask 077`, then `chmod 600`) and never echo/log secret values. Refuse a tracked, unignored, or broadly readable target; select a safe secret store instead.
   - Hidden entry for secrets (`read -s`); idempotent upserts into `.env`; CI secret writes only for values CI actually references. Re-running must detect an existing matching value and skip or ask before replacement. Agent-collected secrets use the harness's secure input mechanism, never chat or `clarify-change`.
   - External provisioning/migration steps MUST be explicitly confirmed, detect already-completed state, and offer safe resume/skip; do not claim an action was executed unless the user reports its result.
   - A `confirm` gate before any irreversible action; a closing summary of what was captured and where it landed.
4. **Document platform prerequisites and fallback**: state required shell/browser/credential-manager support, provide a manual URL-copy fallback when `open` is unavailable, and never run the interactive wizard in tests.
5. **Verify statically, never end-to-end**: use static checks (`bash -n`, `shellcheck` if available) and make the script executable within that scope. Trace every value to its intended target and each CI secret to the exact `secrets.*` reference. Do not run the wizard — it opens browsers and blocks on human input. Report unavailable or unrun checks honestly.
6. **Hand off**: tell the user how to run it. Generation is not permission for provisioning, migrations, production changes, or CI secret writes. Wizards are ephemeral by default; propose deletion after use. Commit only with a matching commit grant for a requested repeatable setup path, then link it from the README within the edit scope.

## Output Contract

```text
wizard:
  path: <absolute script path>
  stages: <count>
  values:
  - name: <variable or secret name>
    source: <where the human gets it>
    target: <environment-file key | CI secret | none>
    secret: true|false
verification: <observed bash -n / shellcheck and static trace results, with exact unrun gaps>
run: <exact command the user runs>
```

Every CI secret name in `values` MUST match a `secrets.*` reference found in the repo's workflows.

## Handoffs

- Use `workflow-authorization` to separate requested generation from execution and external side effects; retain the generated wizard's per-step provisioning and irreversible-action gates.
- Use `clarify-change` only for remaining user decisions, never secret entry.
- Hand off the procedure's irreversible production steps to `operations` for rollout review.
- For values obtainable from a running system, automate only within the matching access/action scope instead of adding human-only steps.

## Error Handling

1. If a stage's UI or command cannot be confirmed, mark it `VERIFY` in the script with instructions to check current docs — never write confident steps you invented.
2. If the procedure turns out to be agent-runnable after all, say so and stop building the wizard.

## Validation Checklist

- [ ] Every stage traces to concrete, confirmed instructions.
- [ ] The repo was read before the user was asked.
- [ ] Secrets use hidden entry and land in the right stores.
- [ ] Irreversible actions sit behind confirmation gates.
- [ ] Static verification results and any gaps are reported; the agent never ran the wizard end-to-end.
- [ ] Ephemeral by default; committed only on explicit request.
