# Git Stack — PR Description Template

```markdown
<!-- stack:start -->
**Stack `<topic>`** · <total> layers · review in any order · completes top-down (<total> → 1) · no auto-complete

| # | Layer | PR | Merges into |
|---|---|---|---|
| 1 | `stack/<topic>/1-<concern>` | !<id> | `<trunk>`, landing PR, completes last |
| 2 | `stack/<topic>/2-<concern>` | **!<id> (this PR)** | `stack/<topic>/1-<concern>` |
| 3 | `stack/<topic>/3-<concern>` | !<id> | `stack/<topic>/2-<concern>` |
<!-- stack:end -->

## <concern of this layer>

<what this layer changes and why, in two or three sentences>

## Review focus

<what to look at closely, and what is deliberately left to a higher layer>
```

Rules:
- Write one copy per PR once every PR ID is known. The block between the markers is identical in every
  PR except for the bold `(this PR)` row.
- `!<id>` links a PR in Azure DevOps; on other servers, use that server's PR reference.
- When the stack changes (a layer added, dropped, or landed early), rewrite the block in every open PR.
- Keep the whole description under 4000 characters, the Azure DevOps limit.
