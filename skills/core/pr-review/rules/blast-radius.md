# Rule: Blast Radius

> Impact: critical

## Description

A change can break code it does not touch. When a changed contract reaches callers outside the diff, those callers are part of the review: breakage there is a finding of this changeset, not a pre-existing issue.

## Apply When

- The diff renames, removes, or changes the signature, return value, raised errors, units, nullability, default, or behavior of a function, method, field, route, event, config key, schema column, or exported symbol.

## Checks

- Search the whole tree for every changed or removed name, including tests, fixtures, config, templates, and string or reflection-based references. When the caller supplies `dangling-refs.py` output from the scanner, verify each listed reference and search the callers of names under `still_defined` and `not_searched` yourself.
- Re-read each caller against the new contract and state a concrete broken case.
- A fix that guards one caller while the shared function stays broken is a finding: the sibling callers still fail.
- Anchor the finding on the changed line that causes the break and name the broken location in the issue: `<changed path:line> — breaks <untouched path:line>: …`.
- Causality decides scope: untouched code that works on the target branch and fails with this diff is in scope; a defect that also fails on the target branch is pre-existing.
- Callers that could not be searched or read go under `not-checked:`.

## Anti-Pattern

Approving a field rename because every changed line is consistent, while an untouched feed handler still reads the old field and fails on every request.
