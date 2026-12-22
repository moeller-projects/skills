# Technical Writing — Validation Checklist

Use the sections relevant to the artifact under review. Record any unmet check with its evidence and impact.

## Trigger Check

- [ ] Task involves writing or improving documentation, README, AGENTS.md, or developer guides.
- [ ] Task is NOT exclusively code implementation with no documentation component.

## Structure Check

- [ ] Purpose is stated in one sentence.
- [ ] Audience is identified with role and knowledge level.
- [ ] Document structure is defined before prose is written.

## Accuracy Check

- [ ] Examples with real side effects were reviewed safely. No deployment, publication or migration was performed merely to check documentation.
- [ ] Commands, paths, and workflow claims are checked against source; runtime verification and unrun gaps are distinguished.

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
