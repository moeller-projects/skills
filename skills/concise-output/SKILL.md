---
name: concise-output
description: Present human-facing answers, progress, and skill results with minimal useful chat and complete records where needed. Use when the user requests direct, no-fluff, ADHD-friendly delivery or during compatible coding, debugging, and DevOps reporting. Preserve explicitly requested inline answers, exact machine payloads, and substantive explanations; do not shorten away evidence limits, safety context, or live decision questions.
allowed-tools: read_file
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Concise Output
  version: "3.0.0"
  summary: Separate brief human delivery from complete domain records, preserving exact data contracts and material gaps.
---

# Concise Output

Format the active caller's result; do not orchestrate decisions, permission checks,
recovery attempts, or another workflow. This presentation-only primitive returns
wording and delivery guidance, not authority to execute or write artifacts.

## Human delivery

- Lead with the actual answer, result, verdict, or blocker. Skip preambles, request
  restatements, routine routing announcements, and closing offers.
- Usually one to three short sentences suffice: result, material limitation or
  decision needed, and a useful artifact link. This is not a hard length limit or
  mandatory set of headings. Small answers can be the entire deliverable.
- State what changed separately from what observed checks prove. Keep material
  failures, partial writes, skipped checks, and residual risks visible; do not
  turn an unrun operation into success or hide it only in a linked report.
- Give a next action only when one remains. Do not invent tasks, fixed step
  counts, empty `Gaps: none`/`Remaining: none` fields, or artificial patch plans.
- For errors, name the location, observed cause or uncertainty, and useful next
  action. A suggested verification command is not evidence that it ran.
- Use short complete sentences for humans. Drop filler, not necessary articles,
  technical precision, uncertainty, or safety qualifiers. Fragments are suitable
  for agent-to-agent prose, not commands, code, identifiers, or exact payloads.
- In long work, update at meaningful milestones, changed risks, blockers, needed
  decisions, or a useful long-running update. Do not restate state every turn or
  echo every tool call, unchanged row, or primitive's completion report.

## Complete records and returns

A domain output contract defines the **payload**, not mandatory human-chat
headings. Preserve its required fields, statuses, evidence, and explicit no-action
markers. When composed, contribute values/references to the caller's single
record; do not emit or save a separate report for every primitive.

When substantial output is within the caller's artifact scope, reuse its existing
canonical ledger/report or requested destination. Within that scope, if no
destination exists, a suitable local default is `.lukas/<topic>-report.md` under
the active working directory, not the original checkout or installed skill directory. Link rather than duplicate specs,
lessons, task graphs, source documents, or other canonical artifacts.

Use only output writes the caller permits; a read-only/no-write instruction still
wins. Do not create a file for a tiny answer or advisory discussion without
artifact scope. Preserve unrelated existing content and inspect the actual file
before linking it. If delivery fails or writes are unavailable, disclose that and
return the required content inline/internal; never invent a successful file.

Keep secrets out of all records and preserve the caller's private-data retention
rules, including sensitive source snapshots in safe temp storage. Check ignore
status before staging; a local report is not implicitly commit content. Do not
change ignore configuration, upload, publish, or broaden operation grants merely
to deliver a report.

For an actual agent transfer, identify the assignment/resume point, accessible
artifact sections, workspace/reference root and revision, relevant evidence and
constraints, and required return. The recipient reads the required contents
before acting. A local path alone is not cross-machine access; disclose missing
access or preserve permitted portable contents. Reuse an existing task brief,
not the session's accumulated history or a new universal handoff envelope.

## Exceptions and correctness

- An explicit inline, code-only, JSON, or other exact-format request wins. Keep
  machine returns and helper stdout protocols intact; a summary or file link is
  not their payload. Never concatenate incompatible root-level contracts and
  assume each consumer can recover its own fields.
- Preserve the complete live decision question, recommendation, examples, and
  free-text support supplied by the caller. Keep consequential action scope,
  targets, and effects visible in permission previews; no opaque “approve?” asks.
- Provide the substance requested, including full explanations or primary text
  such as a rewrite, lesson, PR body, or external reply. Do not force the user to
  open a file to obtain the answer they explicitly requested in chat.
- Concision never changes the caller's verdict, source-owner authority, status
  meanings, verification requirements, or current operation exclusions.

## Resources

- `references/examples.md` — read when calibrating brief chat against full records,
  direct answers, or exact-format exceptions.
- `evals/evals.json` — inspect when reviewing delivery changes; run fresh-model
  cases only with explicit behavioral-evaluation authorization. Score actual
  messages, files, and returns, not reported intentions.
