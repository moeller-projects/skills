# Defect Classes

Check the classes in this order; at equal severity, an earlier class goes first. Adapted from the review method of DietrichGebert/ponytail (MIT).

1. **Bug** — wrong result, crash, missed edge case (empty, zero, last item, rounding, time zone), the same rule implemented differently in two places, a caller broken by the change (`rules/blast-radius.md`). At every limit the changed logic enforces (threshold, range, page size, quota, date boundary), evaluate the value just below, at, and just above it against the rule the code itself states, not only against the ticket's examples.
2. **Risk** — injection, missing or object-unscoped authorization, secrets, weak randomness, unvalidated input at a trust boundary; data loss through swallowed errors, writes in the wrong order, or a missing transaction.
3. **Scale** — correct for one user, wrong at the expected load: check-then-write races, work every process or instance repeats, caches and collections that only grow, a query per item, quadratic work on unbounded input, per-process state that must be shared. Take the expected load from the README, deploy config, or work item and name it in `summary`. These are correctness-under-load defects; they need no profiling.
4. **Missing test** — new risky logic (a branch, loop, parser, money, security, data write, or a bug fix) without a test that fails when it breaks. Ask for one meaningful test, not coverage.
5. **Speed** — a large, demonstrable slowdown on a real path is a finding; micro-optimizations are `nit` at most.
6. **Lean** — code that should not exist: dead code, unused options or config, a helper the repository already has (name its path), standard-library, platform, or installed-dependency behavior rebuilt by hand, a new dependency for a few lines, an abstraction with one implementation and no stated reason, near-copies that must change together, a function doing unrelated jobs. Split by job, never by line count.

A limit marked in code as `shortcut: <limit>, <upgrade trigger>` is a recorded decision, not a finding, unless the expected load already crosses it.

Severity: bug, risk, and scale defects that break at the expected load are `blocker` or `major`; a missing test is `major` when the untested code handles permissions, money, security, deleting or changing stored data, or fixes a bug, and `minor` otherwise; a test that exists but wasn't run is not a finding and belongs in `not-checked`; speed and lean findings are `minor` or `nit` unless they cause a bug or the caller's scope check rates them higher.
