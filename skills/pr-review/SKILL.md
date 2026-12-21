---
name: pr-review
description: Use when reviewing a pull request, diff, or changeset and producing author-facing review feedback with an approve / request-changes / comment verdict. Do not use for whole-codebase quality or security review (use `codebase-audit`), test coverage review (use `test-strategy`), infrastructure review (use `operations`), or fetching Azure DevOps PR discussion data (use `azure-devops` for the fetch, then return here for the review).
allowed-tools: read_file
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: PR Review
  version: "5.0.0"
  summary: Review pull requests and changesets against the diff, deliver actionable author-facing findings, and issue a clear verdict.
---

# PR Review

## Purpose

Review pull requests, diffs, and changesets. Inspect what actually changed, produce author-facing findings that are specific and actionable, and close with a verdict the author can act on.


## Workflow

1. MUST scope the review to the changeset: obtain and read the full diff first; open surrounding files to understand changed lines and check every caller of a changed contract (`rules/blast-radius.md`). Investigate available refs/files before asking for missing context. Use `clarify-change` only if a material target or intent choice remains; a missing inaccessible diff is a blocker, not evidence.
2. MUST verify each finding against the actual code before reporting it and state a concrete case: the input or state and the wrong result it produces. If a finding cannot be confirmed from the available context, mark it as a question, not a defect.
3. MUST sort findings by severity: blocker → major → minor → nit, and number them F1…Fn in that order so authors and fix commits can cite them.
4. MUST keep pre-existing, untouched code out of findings; list it under out-of-scope instead.
5. MUST issue exactly one verdict: `approve` only when no blocker or major findings remain; `request-changes` whenever any blocker or major finding exists; `comment` only for informational reviews with no blocker or major finding. A clean review MUST use `findings: - none` and still provide a substantive summary and residual-risk statement.
6. MUST list what mattered but could not be checked under `not-checked:`, and state residual risk that remains even if the changeset merges as-is. Use `workflow-authorization` for any execution or publication; a review request does not authorize implementation, test/build/restore execution, or posting.

## Output Contract

Complete review payload; human delivery follows `concise-output`. An authorized report-file write does not permit code, Git, or external changes. Without output-write scope, return the required payload inline/internal. Default:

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
- Use `workflow-authorization` for execution and external posting boundaries.
- Use `clarify-change` for genuine user-owned scope/intent decisions left after inspection, then resume review. Preserve confirmed findings and their required verdict.
- When the requested review includes work-item fulfillment, use `work-item-alignment` for the source baseline and complete alignment evidence in the caller's addendum; do not infer fulfillment from a linked title or rewritten spec.
- Hand off to `test-strategy` when the changeset lacks meaningful coverage for its behavior.
- Hand off to `review-response` when the author asks you to act on review feedback received from others.
- Terminal skill for the review artifact itself — the verdict and findings are the final output.

## Error Handling

1. Local: If a hunk lacks context to judge, request the surrounding file rather than guessing.
2. Flow: If the diff is too large to review responsibly in one pass, review by commit or by directory and state the split explicitly.
3. Recovery: If the author disputes a finding with evidence, re-verify against the code and either withdraw it with a one-line reason or keep it with the counter-evidence cited.

## Human-in-the-Loop

The local advisory verdict needs no human approval, including reviews of
authentication, authorization, payments, or data deletion. Its evidence and
severity rules still apply. Posting comments, votes, or verdicts is a separate
external write: use `workflow-authorization` for that exact target and payload,
reusing a matching explicit grant rather than asking twice.

## Validation

Apply the operating rules above when finalizing every review. For the detailed checklist, read `tests/validation-checklist.md` only when validating a completed review; run `tests/run-validation.py` only when the user explicitly requests test execution.

## Bundled resources

- Read `assets/templates/output.md` when formatting the review artifact.
- Read `assets/examples/happy-path.md` when a concrete standard review example is useful.
- Read `assets/examples/edge-case.md` when reviewing an oversized diff.
- Run `scripts/validate-output.py` when checking a generated review against the output contract.
- Read `references/workflow.md` when the review needs detailed step-by-step workflow guidance.
- Read `references/examples.md` when sample reviews beyond the templates are needed.
- Read `rules/diff-first.md` when applying detailed diff-scope guidance.
- Read `rules/verdict-discipline.md` when resolving verdict consistency.
- Read `rules/comment-quality.md` when drafting or revising findings.
- Read `rules/scope-guard.md` when separating changed code from out-of-scope observations.
- Read `rules/blast-radius.md` when the diff changes or removes a contract that other code may depend on.
- Read `references/defect-classes.md` when hunting for findings or assigning a defect class and severity.
- Run `tests/run-validation.py` only when the user explicitly requests test execution; it validates the bundled output validator.
