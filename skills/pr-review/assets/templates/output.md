# PR Review — Output Template

```text
verdict: approve | request-changes | comment
summary: <one line: what the changeset does and its overall quality>

findings:
- F1 [blocker|major|minor|nit] path:line — issue
  why: <why it matters: the concrete case>
  suggestion: <concrete change>

out-of-scope:
- <pre-existing issue or follow-up — one-line reason>

not-checked:
- <what mattered but could not be read or verified>

risk:
- <what could still go wrong after merge>
```

Rules:

- Exactly one verdict line.
- `findings:` contains `- none` when the changeset is clean; never fabricate nits.
- `out-of-scope:` contains `- none` when nothing was observed.
- `not-checked:` contains `- none` when everything that mattered was checked.
- Number findings F1…Fn in severity order.
- Every finding references a line inside the changeset.
