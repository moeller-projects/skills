# Rule: Smallest Complete Change

> Impact: high

## Description

Implement the approved behavior with the least new code that fully works, without cutting the safety floor. Be lazy about the solution, never about the change: every caller, test, fixture, config entry, and export the change affects is part of the work. Adapted from DietrichGebert/ponytail (MIT).

## Apply When

- Writing the GREEN implementation for a behavior slice, fixing a bug, or making a change a task brief or review finding asks for.

## Checks

- Map the reach before editing: callers, tests, fixtures, config, exports, and docs the change must update, and what it could break or expose for users.
- Take the first option that fully works: (1) skip what nobody asked for and name it in one line; (2) reuse what this codebase already has, the way surrounding code uses it; (3) the standard library or platform, unless the project has its own (a house component beats a native widget); (4) an installed dependency, never a new dependency for a few lines; (5) one line a reader understands at a glance; (6) otherwise the minimum code that works.
- Add no unrequested abstraction, wrapper, option, config, type conversion, or "for later" code; keep the codebase's layers, interfaces, and conventions.
- Between options of equal size, take the one that is correct on edge cases. Moved or merged code keeps its error handling and validation.
- Mark a deliberate limit in code as `shortcut: <limit>, <upgrade trigger>`.
- The ladder chooses how to implement the approved brief, never what to drop from it: when a smaller option than the brief exists, finish the brief and record the smaller option as a ruling or open question.
- Never cut validation at trust boundaries, error handling that prevents data loss, security, accessibility, or anything the spec or acceptance criteria require.

## Anti-Pattern

Building a 300-line calendar when the repository's input component plus the browser's native date input does the job; or shipping the five-line version that drops the path-traversal guard.
