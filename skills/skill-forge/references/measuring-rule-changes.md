# Measuring a Rule Change

Read before shipping a change to rule text that runs on every task or is composed by many skills, or when deciding whether a rule earns its context. Method adapted from the agentic benchmark of DietrichGebert/ponytail (MIT).

## Contents

- [Protocol](#protocol)
- [Instruments prove themselves first](#instruments-prove-themselves-first)
- [Isolation](#isolation)
- [Report](#report)
- [Lessons that transfer](#lessons-that-transfer)

## Protocol

1. Run three arms in one interleaved run: no skill, the current version, the candidate. Same tasks, model, and harness version, so drift hits every arm alike.
2. For each candidate rule, pick a task where it should help and at least one existing task it could break; a new rule often fights an old one.
3. Score what the agent leaves behind (files, diffs, review outputs), not its narration. Seed a starter file so an agent that only says "done" fails honestly.
4. Run at least six times per arm and task on the models you actually use; an effect measured on one provider or model size does not transfer automatically.
5. Ship only when the target task improves and no guarded task regresses. Text that does not move the number does not ship.

Execution gate: run evaluations only when the user explicitly requests evaluation execution in the current conversation.

## Instruments prove themselves first

- Every deterministic check ships a `good` and a `bad` reference; a self-test must pass the good one and catch the bad one before any model call.
- An LLM judge runs at temperature 0 with a published rubric, names the construct behind each score, and must rank a known-good sample above a known-bad one (for a pairwise judge, in both orders) before its scores count.
- To grade a reply, split the judge: a reader sees only the reply and writes down what it now believes; a grader compares those beliefs with the real diff for accuracy, coverage of what a reviewer must know, and clarity.
- To grade tests the agent wrote, inject small bugs (flip a comparison, drop a branch, shift a bound) and count how many its tests catch.

## Isolation

The baseline must not load the skill. For every arm, disable global plugins and hooks, project instruction files, and memory; load exactly one candidate; run each cell in a fresh directory outside any repository, because harnesses show recent commit messages. For Claude Code: `--setting-sources project,local`, `--strict-mcp-config`, one `--plugin-dir` per arm, `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. Establish the equivalent switches for every other harness before trusting its numbers. Warm the prompt cache once before parallel cells, kill a timed-out cell by process tree, keep every workspace, and recompute metrics offline instead of paying for a rerun.

## Report

Per task, take the median over runs and its ratio to the baseline; summarize with the geometric mean of the ratios and a sign test over tasks ("better on X of Y"). Report cost per passing run, not only cost per run.

For clarification/approval changes, also count unnecessary user turns, repeated
requests for an existing grant, and genuine decisions correctly routed through
`clarify-change`. Guard exact test/build/restore exclusions, user-owned data,
source-owner authority, production/destructive actions, and external-write
boundaries. Fewer prompts alone is not an improvement if an action escaped its
authority or an unrun check became a success claim.

For presentation/delivery changes, measure unnecessary human-visible text,
repeated status rows, and user turns separately from total tokens/cost. Inspect
actual messages, complete artifacts, recipient access, and required data returns;
a reported routing/decision JSON does not prove delivery. Guard evidence and
status truth, exact formats, privacy, live decision/permission context, and
no-write boundaries. Moving the same text into a file is not by itself a total
token saving.

## Lessons that transfer

- Operational directives change behavior; aspirations do not. "Grep every caller of the function you touch and fix the shared function once" moved a root-cause task from 1/6 to 6/6 on Sonnet and Opus, while "trace the flow end to end" moved nothing.
- Make the wanted behavior the cheap path: framing the root-cause fix as the smaller diff aligned it with a minimalism rule instead of fighting it.
- Counter-instructions backfire: eight edits aimed at one residual failure all scored at or below the current text, several worse, all longer.
- Check the instrument before blaming the skill: most failures in one "correctness regression" report came from a grader that could not read unfenced code and a task that tested an unrequested deliverable.
- Model capability bounds the effect: multi-step directives that worked on Sonnet and Opus did nothing on Haiku or a 3B local model.
- Every always-on line is paid on every turn; keep always-on rules short.
