# Rule: Command Accuracy

> Impact: high

## Description

Commands, paths, flags, and workflow steps must match the repository or system reality so the doc can be executed as written.

## Apply When

- The document contains runnable commands or file references.

## Checks

- Verify syntax, working directory, commands and paths against the current source and toolchain. Distinguish placeholder values from literal arguments.
- Separate checks against source from commands actually executed. List unverified steps. Inspect side effects before running examples, particularly deployment, migration and live-service commands.

## Anti-Pattern

Treating stale commands or guessed paths as current guidance.
