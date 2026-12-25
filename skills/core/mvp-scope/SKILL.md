---
name: mvp-scope
description: "Use when cutting a spec, OpenSpec change, design or task plan down to an MVP, or checking one for overengineering, gold-plating or scope creep. Keeps every stated requirement. For code use test-driven-development."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: MVP Scope
  version: "1.0.0"
  summary: Keep specs, OpenSpec changes and task plans to the smallest version that meets every stated requirement.
  invocation: model
---

# MVP Scope

An MVP here is the smallest plan that meets every stated requirement. It limits how much you add. It never limits what the source asked for.

## Workflow

1. List the floor. This is every source requirement and acceptance criterion, including negative cases, any addition the source owner has acknowledged, and repository policy. Validation at trust boundaries, protection against data loss, security and accessibility belong to it even when the source doesn't mention them.
2. List what the plan adds. Include requirements, scenarios, capabilities, components, interfaces, dependencies, settings, migrations and tasks.
3. For each addition, name the floor item that fails without it. Cut the addition if there is none. "We might need it later" and "it's cleaner" don't count.
4. For each addition you keep, take the first option that meets the floor.
   1. Use what the codebase already does.
   2. Use the platform, standard library or an installed dependency.
   3. Change an existing component.
   4. Add something new.
5. When you go past the first workable option, record the simpler one and the floor item it fails. If you can't name that item, use the simpler option.
6. Record each cut with the event that would bring it back.

If a source requirement itself looks excessive, keep it in the plan and put the smaller alternative to its owner. Only they can drop it.

## OpenSpec artifacts

- **Proposal:** list only capabilities whose behavior changes.
- **Delta specs:** write one requirement per behavior. Give it the scenarios its criteria need, including negative ones. Leave unchanged behavior out.
- **Design:** when the schema makes it optional, skip it unless one of its own conditions applies. Record only decisions that had a real alternative.
- **Tasks:** drop setup, abstraction and cleanup tasks that no requirement needs. Merge tasks that can't ship alone.

Always write the artifacts the schema requires. A short one is fine.

## Output

Add these fields to the caller's record. When reviewing someone else's plan, report the cuts and don't edit it.

```text
mvp: minimal|trim
kept:
- <addition> | needed by <floor ID> | simpler option rejected: <option and the floor item it fails>
cut:
- <addition> | <why nothing needs it> | revisit when <event>
floor_gaps:
- <floor item the plan misses, or none>
```

List under `kept` only what goes past the first workable option. Return `trim` while the plan still contains an addition that nothing needs or a simpler option would replace. A floor gap is a missing requirement, so report it even when the plan is minimal.

## Example

The ticket says "Admins can export one customer as CSV. Support agents get a 403." The draft plan has an export service with pluggable formats, a job queue, an export-history table and an admin check.

- Keep the admin check and its 403 scenario. The second sentence needs them.
- Cut pluggable formats. Revisit when a second format is requested.
- Cut the queue. One customer fits in a normal response. Revisit when bulk export is requested.
- Cut the history table. No criterion mentions it.
- Replace the service with an endpoint on the existing customer controller.
