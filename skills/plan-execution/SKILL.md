---
name: plan-execution
description: Execute a confirmed implementation plan task by task until done, with per-task proof and review. Use when you have a confirmed plan or task breakdown and the user wants it implemented — inline in this session, through fresh subagents per task, or with parallel agents for independent problem domains. Covers continuous execution without check-in pauses, ledgered rulings on plan defects, per-task review gates, and a final whole-branch review. Do not use when no confirmed plan exists yet (use task-planning or spec-writing), when requirements are still unclear (use discovery), or for a single trivial task that needs no plan.
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode
metadata:
  title: Plan Execution
  version: "4.0.0"
  summary: Execute a confirmed plan to completion with per-task proof, review gates, and ledgered rulings.
---
# Plan Execution

## Purpose

Turn a confirmed plan into finished work continuously, with per-task review and a durable record. Use `workflow-authorization` for scoped permission reuse and missing grants, and `clarify-change` for genuine user decisions after fact-finding. Internal reviews and routine technical defaults are not approval checkpoints. Report implementation separately from unrun verification, and contribute evidence to the active caller's report when composed.


## Workflow

1. Set up: reuse or establish isolation via `git-worktrees`; never start implementation on the default branch without explicit authorization. Read the plan and spec; resolve technical conflicts against the spec, preserving source work-item authority through `work-item-alignment` when applicable. Reuse the caller's ledger or create the requested local progress record, not a second competing ledger. Record operation/target/limits and the source of matching grants through `workflow-authorization`; collect related missing grants once, not per task. After context loss, reconcile the ledger and actual `git log`, never re-implement recorded commits blindly.
2. Pre-flight: scan the plan for cross-task interface conflicts — for every task consuming what an earlier task produces, check that producer and consumer agree. Rule on each conflict against the spec before Task 1.
3. Choose the execution mode:
   - **Subagent mode** (preferred when available and permitted): dispatch one fresh implementer per task with a review after each; honor user/harness limits.
   - **Inline mode**: execute tasks yourself when requested or delegation is unavailable/prohibited — never fabricate a dispatch or seek approval merely to substitute disclosed inline review.
   - **Parallel dispatch**: only for independent problem domains with no shared state and no overlapping write scopes (e.g. unrelated failing test files); related failures are investigated together, not split.
4. Execute continuously within the authorized plan. Do not ask "should I continue?" between tasks, after reviews, or at skill handoffs. Block only affected work when a missing grant, unresolved material intent, destructive/security boundary, or evidence-backed plan defect prevents safe progress; continue independent authorized tasks. Investigate facts and choose obvious technical defaults yourself. Use `clarify-change` for the remaining human decision, then resume covered work automatically without a final confirmation.
5. **Assess every command operation internally.** Apply `workflow-authorization` to test, restore/install, build, packaging, migration, deployment, and other side effects. Reuse matching explicit grants; a combined answer may grant several separately recorded operations. Tests alone never authorize implicit restore/build. Prefer a supported no-restore/no-build form when only tests are authorized; otherwise leave the command unrun. Record each observed result and unrun operation, not a new approval prompt per task.
6. When output contradicts the plan: use `debugging` for wrong code, not symptom patches. For a technical plan defect, choose the smallest spec-satisfying correction and ledger `Ruling: <finding> — <decision and why> — <cost if wrong>`. Material requirement/scope changes go through `clarify-change` and, for work items, `work-item-alignment`; a ruling cannot invent owner authority or a new operation grant. Reconcile only affected tasks/evidence before resuming.
7. After all tasks: run the bounded whole-branch review in `references/review-rounds.md` automatically. Prefer a fresh reviewer with no session history; if unavailable or prohibited, disclose a separate inline pass as `not independent`, without asking permission just for the substitution. Pass ledgered rulings so rejected findings need a new concrete case. Fix critical/important findings within scope, ledger minor ones, and stop after a clean round or three rounds with blockers still open. Internal review is not test/evaluation authorization.
8. Return to the active controller's next authorized phase. Without a controller, use `branch-integration` for landing the work, honoring any route already selected rather than manufacturing a new menu.

## Subagent Dispatch Contract

- One dispatch describes one task — never the session's history. Include: one line of project context, the task brief as the single source of requirements (exact values, signatures, and test cases verbatim), interfaces and rulings from earlier tasks the brief cannot know, a pointer to `test-driven-development` and its `rules/smallest-complete-change.md` (session-level steering may not reach a subagent), and the expected report format. Do not paste accumulated prior-task summaries into later dispatches.
- Include the absolute workspace/reference root, reviewed revision/base and relevant uncommitted scope, existing rulings/grant sources and exclusions, caller resume point, and required return. A complete referenced brief may replace copied text only if the recipient can access and reads its exact requirements before acting. Name an output-only permitted report path, or require an inline return; a source-read-only brief does not imply file-write permission.
- An implementer never dispatches its own subagents — review arrives from the controller, after the report.
- Handle the four report statuses: DONE → dispatch the task review; DONE_WITH_CONCERNS → read concerns, address correctness or scope doubts before review; NEEDS_CONTEXT → supply what is missing and re-dispatch; BLOCKED → change something before retrying (more context, a smaller task split, or a ledgered plan ruling) — never force an unchanged retry.
- The per-task review checks spec compliance AND code quality against the full task diff since its base commit, never just `HEAD~1`. Give a fresh reviewer the brief, report, and diff without pre-judging findings. If independent review is unavailable/prohibited, the controller performs a separate file-grounded pass labeled `not independent`; an implementer's self-check alone is not the gate. Fix and re-review automatically, bounded to three rounds before surfacing unresolved blockers.
- Dispatch implementation subagents sequentially — parallel implementers conflict. Reserve parallel dispatch for independent domains.

## Output Contract

Keep these complete values in the existing execution record or contribute them to the active controller. Use `concise-output` for human progress/final delivery rather than emitting multiple exact output blocks:

```text
status: complete|in_progress|blocked
mode: subagent|inline|parallel
tasks:
- id: <task id>
  status: done|in_progress|blocked
  evidence: <observed verification, or "not run — not authorized">
  review: <verdict and independence, or "pending">
rulings:
- <finding — decision — cost if wrong, or "none">
final_review:
- <rounds run, reviewer independence, last-round verdict, and ledgered decisions, or "pending">
open_risks:
- <minor findings parked in the ledger, or "none">
verification:
- <implemented-work status and authorized verification status>
```

`status` MUST be one of the three listed values. A task is `done` when the implementation exists and its review gate passes; authorized verification evidence is also required when the user requested that verification. If verification was not explicitly authorized, report it as unrun rather than treating it as an implementation failure. `complete` requires a clean final review and must distinguish implemented work from verification that was not run.

## Handoffs

- Use `workflow-authorization` for scope/grant reuse and `clarify-change` for unresolved user decisions, returning to the authorized queue automatically.
- Use `work-item-alignment` when source work-item requirements or scope-owner evidence constrain the plan.
- Hand off workspace isolation to `git-worktrees`.
- Hand off per-task test discipline to `test-driven-development`; wrong-code failures to `debugging`.
- Use `pr-review` for task/branch diff review; recommend `codebase-audit` only for separately requested systemic codebase review.
- Hand off incoming review feedback during execution to `review-response`.
- Hand off completion proof to `verification-before-completion`; return the finished branch to the active controller, or use `branch-integration` when landing is the next requested phase.

## Error Handling

1. If context is lost mid-plan, resume from the ledger and `git log` at the first task without a completion record; completed tasks' commits exist even when memory does not.
2. If a subagent reports BLOCKED, diagnose the class of blocker — missing context, oversized task, defective plan — and change that one thing before re-dispatching.
3. If no safe authorized task remains, report the exact blocker. Use `clarify-change` only for the intent decision the evidence cannot settle; permissions follow `workflow-authorization`.
4. If parallel changes overlap, stop dispatching and resolve the overlap within scope. Run only checks whose test/build/restore operations are authorized, reusing matching grants; otherwise report them as unrun.

## References

- `references/review-rounds.md` — read before the whole-branch review rounds in step 7.

## Validation Checklist

- [ ] Existing isolation was reused, or missing creation permission was collected; any in-place/default-branch work had explicit authorization.
- [ ] A ledger recorded task completions and every ruling.
- [ ] Pre-flight checked cross-task interfaces before Task 1.
- [ ] When test execution was authorized, every task was watched failing, then passing; otherwise verification was reported as unrun.
- [ ] Every completed task passed a separate bounded review gate; unavailable independence was disclosed, not fabricated or made a new approval round.
- [ ] Dispatches contained one task with exact values — never session history.
- [ ] Execution stayed continuous; only affected permission, intent, safety, or plan blockers paused work, with independent authorized tasks continuing.
- [ ] Whole-branch review rounds ran before handoff until one found no critical or important finding (or stopped after three and surfaced them), each by a fresh reviewer or recorded as not independent; authorized verification was run when requested and otherwise reported as unrun.
- [ ] Parallel dispatch was used only for independent domains with disjoint write scopes.
