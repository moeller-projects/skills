---
name: pr-review
description: "Use when reviewing a pull request or diff for concrete defects, caller impact and a verdict. For feedback on your code use review-response."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: PR Review
  version: "6.4.0"
  summary: Review pull requests and changesets against the diff, deliver actionable author-facing findings, and issue a clear verdict.
---

# PR Review

## Purpose

Review pull requests, diffs, and changesets. Inspect what actually changed, produce author-facing findings that are specific and actionable, and close with a verdict the author can act on.

## Workflow

1. Read the complete diff first. Inspect surrounding code and check every caller of a changed contract. On re-review, account for prior findings first.
2. Verify each defect with a concrete case showing the input or state and wrong outcome. Phrase unresolved concerns as questions. Address the code respectfully. Anchor each finding on a changed line and identify any broken caller. Search the tree before calling code dead.
3. Keep pre-existing issues out of scope. Sort findings by severity and number them F1…Fn. Give the author a specific remedy.
4. Return one advisory verdict. Blocker or major findings require `request-changes`. Otherwise use `approve` or `comment` for information only. Report residual risk and meaningful gaps in `not-checked`.
5. Before returning the review, pipe the complete plain-text contract to `python scripts/validate-output.py`. Fix errors and rerun. Report unavailable validation and assess substance separately.

## Output Contract

An authorized report-file write does not permit code, Git, or external changes. Without output-write scope, return the required payload inline/internal. Default:

```text
verdict: approve | request-changes | comment
summary: <one line describing the changeset and overall quality; name the expected load when it matters>

findings:
- F1 [blocker|major|minor|nit] path:line — issue
  why:
  suggestion:

out-of-scope:
- ...

not-checked:
- <callers, files, or behavior that mattered and could not be checked, or none>

risk:
- ...
```

When the changeset is clean, `findings:` contains a single `- none` line instead of fabricated nits.

## Handoffs

- Accepts work from `codebase-onboarding` once the changeset to review is identified.
- Accepts GitHub or Azure DevOps pull request review requests routed from `azure-devops`.
- Recommend `codebase-audit` for systemic code issues beyond the diff; keep this review scoped.
- When the requested review includes work-item fulfillment, use `work-item-alignment` for the source baseline and complete alignment evidence in the caller's addendum; do not infer fulfillment from a linked title or rewritten spec.
- Hand off to `test-strategy` when the changeset lacks meaningful coverage for its behavior.
- Hand off to `review-response` when the author asks you to act on review feedback received from others.
- Terminal skill for the review artifact itself — the verdict and findings are the final output.

## Error Handling

1. Local: If a hunk lacks context to judge, request the surrounding file rather than guessing.
2. Flow: If the diff is too large to review responsibly in one pass, review by commit or by directory and state the split explicitly.
3. Recovery: If the author disputes a finding with evidence, re-verify against the code and either withdraw it with a one-line reason or keep it with the counter-evidence cited.

## Bundled resources

- Read `tests/validation-checklist.md` when auditing a verdict or checking an incomplete review.

- Read `assets/templates/output.md` when a separate review template is needed.
- Read `assets/examples/happy-path.md` when a concrete standard review example is useful.
- Read `assets/examples/edge-case.md` when reviewing an oversized diff.
- Read `references/workflow.md` when the review needs detailed step-by-step workflow guidance.
- Read `references/examples.md` when sample reviews beyond the templates are needed.
- Read `rules/blast-radius.md` when the diff changes or removes a contract that other code may depend on.
- Read `references/defect-classes.md` when classifying a subtle defect or weighing severity.
- Use `scripts/dangling-refs.py --base <ref> [--worktree | --after-merge]` for removed or renamed functions, methods and classes only. Check signatures, properties and constants with the project build or type checker when in scope. Exit code 0 covers only the names it searched. Check the callers of every name under `still_defined` and `not_searched` yourself, or list them under `not-checked`. `--after-merge` also finds callers that the target gained since the branch started, and reports merge conflicts.
- Run `tests/run-validation.py` when changing the output contract or validator.

## Rules

- `rules/comment-quality.md` — read when a finding needs a concrete example or a dead-code check.
- `rules/diff-first.md` — read when choosing a base or splitting a large diff.
- `rules/scope-guard.md` — read when a defect may predate the change.
- `rules/verdict-discipline.md` — read when re-reviewing or resolving a disputed verdict.
