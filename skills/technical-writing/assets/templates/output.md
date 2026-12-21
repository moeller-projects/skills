# Technical Writing — Output Template

## Default (doc plan + changes + gaps)

```text
doc:
- purpose: <one sentence — what this document enables the reader to do>
- audience: <role and knowledge level, e.g., "backend engineer, unfamiliar with auth flow">
- structure:
  1. <section name> [<mode>] — <what it covers>
  2. <section name> [<mode>] — <what it covers>
- format:
  - type: markdown|html
  - reason: <why this format matches consumption>
- artifact:
  - <filename>

# <mode> must be one of: tutorial, how-to, reference, explanation — see rules/diataxis-mode.md

changes:
- <file or section> — <what changed and why>

gaps:
- <missing information or follow-up doc needed>
```

## Diff-Oriented Update (still include the full contract)

```text
doc:
- purpose: <what the updated document must enable>
- audience: <who reads the document and what they already know>
- structure:
  1. <section name> [<mode>] — <what stays or changes>
- format:
  - type: markdown|html
  - reason: <why this format matches consumption>
- artifact:
  - <filename>

changes:
- <file> — update existing content via diff instead of full replacement

gaps:
- <missing information that still blocks publishing>

--- <file>
+++ <file>

@@ -<line>,<count> +<line>,<count> @@ <section heading>
- <removed line>
+ <added line>

reason: <why this change was made>
```

## Decision Record

```text
decision:
  context: <what problem or prior state led to this decision>
  decision: <the choice that was made>
  reasoning: <why this choice was selected over alternatives>
  tradeoffs: <costs, risks, or downsides introduced>
  reuse_scope: <where this pattern applies again>
```

## Rules

- State purpose and audience before expanding any prose.
- Apply requested targeted revisions in place and show the material diff; preserve unrelated/user-owned content. `workflow-authorization` governs unrequested wholesale replacement.
- List every gap explicitly; do not silently omit missing information.
- Check every command, path, and step against source; distinguish runtime-verified results from unrun guidance and report exact gaps. Compose primitive evidence into the caller's report.
