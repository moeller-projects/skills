---
name: plan-execution
description: "Use when implementing a confirmed task graph with per-task checks and reviews. For task breakdown use task-planning."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: Plan Execution
  version: "5.2.0"
  summary: Execute a confirmed plan to completion with per-task proof, review gates, and ledgered rulings.
---
# Plan Execution

## Purpose

Execute the confirmed graph continuously. Keep per-task evidence and review results in the caller's ledger.

## Workflow

1. Set up: reuse or establish isolation via `git-worktrees`; never start implementation on the default branch without explicit authorization. Read the plan and spec; resolve technical conflicts against the spec, preserving source work-item authority through `work-item-alignment` when applicable. Reuse the caller's ledger or create the requested local progress record, not a second competing ledger. After context loss, reconcile the ledger and actual `git log`, never re-implement recorded commits blindly.
2. Pre-flight: scan the plan for cross-task interface conflicts — for every task consuming what an earlier task produces, check that producer and consumer agree. Rule on each conflict against the spec before Task 1.
3. Choose the execution mode. Read `references/dispatch.md` only for permitted delegation.
   - **Subagent mode** (preferred when available and permitted): dispatch one fresh implementer per task with a review after each; honor user/harness limits.
   - **Inline mode**: execute tasks yourself when requested or delegation is unavailable/prohibited — never fabricate a dispatch or seek approval merely to substitute disclosed inline review.
   - **Parallel dispatch**: only for independent problem domains with no shared state and no overlapping write scopes (e.g. unrelated failing test files); related failures are investigated together, not split.
4. Continue independent tasks when a dependency blocks progress. Reconcile plan defects against the spec and source evidence.
5. Run the affected tests and build for each slice. Record the revision, inputs, command and observed result or blocker. Review the full task diff from its base for spec compliance and code quality before marking it done. Prefer an independent review when permitted. Otherwise perform a separate file-based pass labeled `not independent`. Fix and re-review for up to three rounds, then surface unresolved blockers. If a slice still fails its checks after three attempts, follow `references/failed-slice.md` before you start another task.
6. When output contradicts the plan: use `debugging` for wrong code, not symptom patches. For a technical plan defect, choose the smallest spec-satisfying correction and ledger `Ruling: <finding> — <decision and why> — <cost if wrong>`. Reconcile material work-item scope changes with `work-item-alignment`; a ruling cannot invent owner authority or a new operation grant. Reconcile only affected tasks/evidence before resuming.
7. After all tasks: run the bounded whole-branch review in `references/review-rounds.md` automatically. Prefer a fresh reviewer with no session history; if unavailable or prohibited, disclose a separate inline pass as `not independent`, without asking permission just for the substitution. Pass ledgered rulings so rejected findings need a new concrete case. Fix critical/important findings within scope, ledger minor ones, and stop after a clean round or three rounds with blockers still open.
8. Return to the active controller's next authorized phase. Without a controller, use `branch-integration` for landing the work, honoring any route already selected rather than manufacturing a new menu.

## Output Contract

Keep the following values in the caller's execution record.

```text
status: complete|in_progress|blocked
mode: subagent|inline|parallel
tasks:
- id: <task id>
  status: done|in_progress|blocked
  evidence: <observed verification, or "not run — <reason>">
  review: <verdict and independence, or "pending">
rulings:
- <finding — decision — cost if wrong, or "none">
final_review:
- <rounds run, reviewer independence, last-round verdict, and ledgered decisions, or "pending">
open_risks:
- <minor findings parked in the ledger, or "none">
verification:
- <implemented-work status and observed verification status>
```

A `done` task requires implementation, a passing review and the checks for that slice. Record excluded or unavailable checks and their impact. `complete` also requires a clean whole-branch review. Return to the caller at the end of the plan.

## Handoffs

- Use `work-item-alignment` when source work-item requirements or scope-owner evidence constrain the plan.
- Hand off workspace isolation to `git-worktrees`.
- Hand off per-task test discipline to `test-driven-development`; wrong-code failures to `debugging`.
- Use `pr-review` for task/branch diff review; recommend `codebase-audit` only for separately requested systemic codebase review.
- Hand off incoming review feedback during execution to `review-response`.

## Error Handling

1. If context is lost mid-plan, resume from the ledger and `git log` at the first task without a completion record; investigate missing or unreachable SHAs before repeating work.
2. If a subagent reports BLOCKED, diagnose the class of blocker — missing context, oversized task, defective plan — and change that one thing before re-dispatching.
3. If no safe authorized task remains, report the exact blocker.
4. If parallel changes overlap, stop dispatching and resolve the overlap within scope.

## References

- `references/review-rounds.md` — read before the whole-branch review rounds in step 7.
- `references/dispatch.md` — read before delegating a task or handling a returned task report.
- `references/failed-slice.md` — read when a slice still fails its checks after three attempts.
