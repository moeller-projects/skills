# Rule: Command Accuracy

> Impact: high

## Description

Commands, paths, flags, and workflow steps must match the repository or system reality so the doc can be executed as written.

## Apply When

- The document contains runnable commands or file references.

## Checks

- Check syntax, commands, and workflow claims against current source/toolchain evidence; paths and filenames are exact and current.
- `workflow-authorization` governs any execution, including test/build/restore side effects. Documentation work does not authorize running its commands; distinguish source-checked guidance from runtime results and list unrun gaps.

## Anti-Pattern

Treating stale commands or guessed paths as current guidance.
