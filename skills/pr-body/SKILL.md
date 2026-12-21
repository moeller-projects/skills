---
name: pr-body
description: Write the body of a pull request. Use when creating or updating a PR description, when a change is about to be opened for review, or when a PR body needs to explain a diff. Produces the smallest visual that makes the change clear, before/after evidence that it works, and a merge-danger call with blast radius. Do not use for reviewing a PR's content (use pr-review), planning the commits and branches behind it (use git-planning), or managing a stacked PR (use gh-stack).
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: PR Body
  version: "3.0.0"
  summary: Write PR bodies with the smallest clarifying visual, before/after evidence, and an honest call on what merging risks, including explicit verification gaps when proof is not authorized.
  invocation: model
allowed-tools: read_file
---

# PR Body

## Purpose

Produce a PR body a reviewer can act on in one read: the smallest clarifying visual, observed evidence and its gaps, and an honest call on merge risk. Drafting a body is not permission to publish it or run proof commands; use `workflow-authorization` for those actions.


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
- **Evidence** is before/after and concrete when available. Use observed screenshots for visual changes or observed output/tests for behavior; identify what is unavailable or unrun instead of implying proof. Reuse matching operation grants through `workflow-authorization`; a request to write a PR body alone does not grant tests, builds, restores, or experiments.
- **Merge Danger** names the door: two-way (cheap to roll back) or one-way (destructive, schema, data, or hard-to-reverse), plus blast radius — who or what breaks if this is wrong: consumers, layout, mobile, migrations, downstream stacks.
- **Not done** and **Action needed** carry what a reviewer must know before merging; write `none` rather than omitting them.
- Match the repo's PR template when one exists; this contract fills any section the template leaves open.

## Handoffs

- Use `workflow-authorization` for proof commands and external PR updates.
- Use `clarify-change` for material audience/scope/intent choices left after reading the diff and source artifacts; ordinary presentation choices stay agent-owned.
- Use the caller's `work-item-alignment` record for work-item fulfillment or scope claims. Link the authoritative table rather than duplicating it in the PR body; carry concrete criterion/scope gaps into Not done.
- Hand off review of the PR's content to `pr-review`.
- Hand off unverified evidence claims to `verification-before-completion`; preserve exact unrun gaps when the covered operation lacks authorization or evidence.
- Hand off stack management for stacked PRs to `gh-stack`.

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
