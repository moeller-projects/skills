# Rule: Diff First

> Impact: critical

## Description

Review the changeset, not the codebase. The diff defines the review surface; surrounding files are context, not targets.

## Apply When

- Starting any pull request or changeset review.

## Checks

- For a branch review verify the target ref, merge base and reviewed HEAD. For a local patch identify staged, unstaged and untracked scope. Do not silently include unrelated files.
- Begin with the full diff. Split oversized changes by commit or directory, track coverage and inspect cross-boundary changes together.
- Files outside the diff are opened to understand changed lines and to check callers of changed contracts.
- Every reported finding is anchored on a line inside the changeset; breakage in untouched code names that code in the issue.
- Required behavior that is missing altogether has no line of its own. Anchor it to the changed line closest to where it belongs, such as the spec clause or the neighboring handler, and say what is missing. Never drop it or lower its severity for lack of a line.

## Anti-Pattern

Reviewing the whole file that happens to be touched and reporting pre-existing issues as if the author introduced them.
