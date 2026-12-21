---
name: skill-routing
description: Resolve a task capability to an available catalog skill using repository and forge context. Use when an active workflow needs a variable implementation, such as selecting a stack provider or distinguishing diff review from codebase audit. Return the skill and invocation class without executing it. Do not use when the canonical primitive is already known, to design a whole workflow, or to install skills or grant permission.
license: MIT
compatibility: Python 3.8+ for the optional local resolver (stdlib only). Registry inspection works without Python.
metadata:
  title: Skill Routing
  version: "1.0.0"
  summary: Resolve a capability to an available skill without executing it, guessing missing context, or chaining user workflows.
  invocation: model
---

# Skill Routing

Resolve the current capability, then return to the caller. This is an internal
selector, not another top-level workflow or approval checkpoint.

## Resolve

1. Identify one task capability, such as `stack.manage`, `review.diff`, or
   `review.codebase`. Do not use catalog shape labels such as `rule` or `hybrid`.
   Keep known authorization, clarification, alignment, and verification primitives
   explicit rather than routing them again.
2. Read `assets/routes.json` for registered capabilities and exact context values.
   Establish facts through available read-only evidence before asking anything.
   For forge context, use `github`, `azure-devops`, or `other`; GitHub stack
   support is `stacked_prs: enabled|disabled`, not an assumption from its hostname.
3. Use `scripts/resolve-skill.py` for deterministic lookup, sending this object on
   stdin: `{"capability":"stack.manage","context":{"forge":"azure-devops"}}`.
   Context is a flat string-to-string object. The helper reads installed sibling
   manifests by default; pass `--skills-dir <active directory>` for other roots
   (repeat for multiple roots). Source-repository directories are not proof of
   this session's active installation. Use the harness inventory to identify roots.
4. If Python or active local paths are unavailable, apply the same lookup to the
   harness inventory manually: discard rules whose
   `when` values contradict known context; obtain missing context before matching
   every condition. Require one matching rule and an available target with the
   registered identity and invocation class. Never rank by order or pick another
   provider merely because it happens to be installed.
5. For `needs-context`, inspect the next missing facts and resolve again. An
   inaccessible fact is an evidence/access gap, not a preference to invent. Only
   a genuine user-owned choice goes through `clarify-change`, then returns here.
   Unknown capabilities, unsupported contexts, missing/stale targets, or ambiguous
   registrations return `unavailable`; do not install or substitute automatically.
6. Before describing or handing off to the selected skill, read its active
   `SKILL.md` and confirm its contract and invocation class. Any contradiction
   with the registry is an availability gap, not permission to override it.
   Return a model-invoked selection to the caller; a user-invoked result is only
   a recommendation unless the human already started that workflow. Never start
   it from this resolver. Selection does not widen the caller's authority.

## Result

Return this JSON object as a value to the caller, not a second final report:

```json
{"status":"resolved","capability":"stack.manage","skill":"git-stack","invocation":"model","action":"return","missing_context":[],"reason":"Unique registered route with a matching installed manifest; no execution or authorization granted."}
```

`status` is `resolved`, `needs-context`, or `unavailable`. Unresolved results have
null `skill`/`invocation` and `action: none`. User-invoked selections have
`action: recommend`; model-invoked selections have `action: return`, never execute.
`missing_context` lists the next facts to inspect, not a mandatory questionnaire.

## Handoffs

- Use `clarify-change` only for an unresolved user decision, then return the
  selection to the existing caller. Do not route known primitives recursively.

## Resources

- `assets/routes.json` — read for capability lookup; generated from repository
  `catalog.json` and target frontmatter by `sync_manifests.py`, never hand-edit.
- `scripts/resolve-skill.py` — use for local read-only resolution; `--help`
  describes stdin, installation roots, and exit codes. It never runs providers.
- `evals/evals.json` — read when evaluating capability selection, catalog
  activation, clarification, authority reuse, and interrupted workflows.
- `scripts/validate-evaluations.py <responses.json>` — run with evaluation/test
  permission to grade captured actual model decisions and routing results.
- `tests/run-validation.py` — run only with test permission to check resolution,
  installed identity/invocation, and captured-response acceptance boundaries.

For behavioral evaluations, start a fresh model context with current descriptions
and named entrypoints; load applicable linked resources. Supply `prompt`, any
`request` and `inventory`, and response-field descriptions/vocabulary, never
`expected`. Capture actual output as `{"id":"...","response":{...}}` rows outside
the installed skill. Inspect actual dialogue and tool behavior as well as fields:
reported decisions do not prove execution. Repair canonical guidance after a
failure rather than memorizing case wording.
