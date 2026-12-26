---
name: pr-body
description: "Use when writing a PR title or description from a diff, test results and merge risks. For review findings use pr-review."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: PR Body
  version: "4.1.1"
  summary: Write PR bodies with the smallest clarifying visual, before/after evidence, and an honest call on what merging risks, including gaps in verification.
  invocation: model
---

# PR Body

## Purpose

Produce a PR body a reviewer can act on in one read: the smallest clarifying visual, observed evidence and its gaps, and an honest call on merge risk.

## Output Contract

Produce exactly this structure:

```markdown
## Summary

<the smallest visual that makes the key point clear>

## Evidence

- **Before:** <observed screenshot/output/run, or unavailable with reason>
  **After:** <observed screenshot/output/run, or unverified with the precise gap>

## Merge Danger

**Door:** <one-way or two-way>

**Blast Radius:** <one-word scope of potential impact, with optional one-line ramifications>

**Not done:** <asked or implied by the work item but not in this PR, and skipped checks — or none>

**Action needed:** <what someone must do before or after merge: config, migration, consumer update — or none>
```

## Rules

- No preambles; prose stays brief. Use the project's domain vocabulary (read `GLOSSARY.md` if the repo has one).
- **Summary** picks the smallest adequate view: pseudocode for logic, a call tree for control flow, a shallow file tree for layout or ownership, a diff-sketch when the surrounding shape already exists and only the delta matters, Mermaid only for genuinely graph-shaped relationships. Several small visuals beat one exhaustive one; do not use every form.
- **Evidence** is before/after and concrete when available. Use observed screenshots for visual changes or observed output/tests for behavior; identify what is unavailable or unrun instead of implying proof.
- **Merge Danger** names the door: two-way (cheap to roll back) or one-way (destructive, schema, data, or hard-to-reverse), plus blast radius — who or what breaks if this is wrong: consumers, layout, mobile, migrations, downstream stacks.
- **Not done** and **Action needed** carry what a reviewer must know before merging; write `none` rather than omitting them.
- Match the repo's PR template when one exists; this contract fills any section the template leaves open.

## Handoffs

- Use the caller's `work-item-alignment` record for work-item fulfillment or scope claims. Link the authoritative table rather than duplicating it in the PR body. If readers can't open it, as with a table in a local ledger, add one line per criterion under Evidence with its ID, result and check. Carry concrete criterion/scope gaps into Not done.
- Hand off review of the PR's content to `pr-review`.

- Hand off stack management for stacked PRs to `gh-stack` on GitHub with stacked PR support, and to `git-stack` on Azure DevOps, plain Git or GitHub without it.

## Error Handling

1. If before/after evidence cannot be produced (no runnable environment or explicit authorization), state what was observed instead and mark the precise verification gap explicitly — never fabricate a run.
2. If the change is too large for one clarifying visual, say so and recommend splitting the PR via `git-planning` before writing the body.

## Validation Checklist

- [ ] Summary leads with a visual, not prose.
- [ ] The visual is the smallest one that makes the change clear.
- [ ] Evidence shows observed before and after runs when authorized and available; otherwise existing observed evidence and the precise verification gap are stated.
- [ ] Merge danger names door type and blast radius.
- [ ] Not done and Action needed are stated, or `none`.
- [ ] Domain vocabulary matches the project's glossary.
