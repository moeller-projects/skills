# Technical Writing — Validation Checklist

Run this checklist before accepting a documentation output as complete.

## Trigger Check

- [ ] Task involves writing or improving documentation, README, AGENTS.md, or developer guides.
- [ ] Task is NOT exclusively code implementation with no documentation component.

## Structure Check

- [ ] Purpose is stated in one sentence.
- [ ] Audience is identified with role and knowledge level.
- [ ] Document structure is defined before prose is written.

## Accuracy Check

- [ ] Commands, paths, and workflow claims are checked against source; runtime verification and unrun gaps are distinguished.
- [ ] `workflow-authorization` governs any execution; documenting a test/build/restore command does not authorize running it.
- [ ] Material audience, term, behavior, or purpose decisions use `clarify-change`, not silent assumptions or an ad hoc question rule.

## Completeness Check

- [ ] All gaps are listed explicitly in the `gaps:` section.
- [ ] No gaps are silently omitted.
- [ ] Requested targeted edits preserve unrelated/user-owned text without a second overwrite approval; an unrequested wholesale replacement needs matching authority.
- [ ] Primitive decisions/evidence are folded into the caller's report, not separate exact output blocks.

## Error Format

```text
error: <what went wrong during documentation>
gap: <missing information that blocked completion>
recovery: <action taken — e.g., asked clarifying question, produced skeleton with TODOs>
```
