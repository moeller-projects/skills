# Rule: Evidence and Bisection

> Impact: high

## Description

Rank hypotheses from observed evidence and narrow one variable at a time. Use binary search when the search space has a reliable good/bad boundary.

## Apply When

- Multiple causes, commits, inputs, configurations, or dependencies could explain the same symptom.

## Checks

- For nested exceptions start with the innermost. Locate the throwing frame at the top in .NET and Node or the bottom in Python. Follow callers past wrappers.
- Record each experiment and change only one variable.
- Use `git bisect` on a reliable good/bad range or halve the input or configuration space. Keep the reproduction fixed. Record the original branch, revision and local changes first. Isolate dirty work, skip untestable candidates and verify the original state after the search.

## Anti-Pattern

Changing code, dependencies, and configuration together, then treating improvement as proof of one cause.
