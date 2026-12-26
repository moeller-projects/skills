# Happy-Path Example — Codebase Audit

## Scenario

A codebase has a null-pointer bug in `userService.ts` alongside broad variable renaming across 15 files.

## Input

- `userService.ts:42` — `user.profile.name` accessed without null check; crashes when profile is absent.
- `userService.ts:9` — a `userId` → `userID` rename propagates into 15 unrelated files.

## Expected Output

```text
findings:
- [high] userService.ts:42 — null dereference on user.profile.name
  why: profile can be absent for OAuth users; causes uncaught TypeError in prod
  fix: guard with `user.profile?.name ?? ''` before access

- [low] userService.ts:9 — rename userId → userID propagates into 15 unrelated files
  why: style preference, no behavioral impact
  fix: defer to a separate cleanup task

patch-plan:
1. userService.ts:42 — apply null guard (high, isolated change)
2. Defer rename — separate cleanup task, zero risk, zero urgency

risk:
- Patch not applied or tested during this audit; the proposed guard uses existing optional-chaining support
```

## Why This Is Correct

- The crash comes first. It is high and not critical, because it affects only users without a profile and loses no data.
- Style cleanup is identified but deferred to keep the patch minimal.
- Patch plan is ordered safest-first.
- Risk distinguishes a proposed fix from applied and verified behavior.
