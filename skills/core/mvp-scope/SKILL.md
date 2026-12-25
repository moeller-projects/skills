---
name: mvp-scope
description: "Use when deciding what a ticket plan, spec, OpenSpec change or product MVP needs and what to leave out, or checking one or its finished diff for overengineering, gold-plating or scope creep. For throwaway experiments use prototype. For writing code use test-driven-development."
license: MIT
compatibility: chatgpt, codex, claude-code, cursor, opencode, pi
metadata:
  title: MVP Scope
  version: "1.1.0"
  summary: Decide what a spec, OpenSpec change or task plan needs, pick the simplest way to deliver it and check that the finished code stays within it.
  invocation: model
---

# MVP Scope

Build the smallest version that does its whole job. Small describes the scope, not the quality. Whatever is in has to work.

## Who decides the scope

- **Fixed scope:** a ticket or settled spec lists what to build. Its requirements and acceptance criteria stay in, and only their owner can drop one. A technical choice the ticket prescribes counts as a requirement. Use the workflow below.
- **Open scope:** the user is still deciding what to build, and nobody knows yet whether the idea works. Listed features are only candidates. Read `references/open-scope.md` first.

If you can't tell, ask. A work-item plan is fixed scope.

## Workflow

1. List the fixed items with the caller's source IDs. Include negative cases and additions the owner has acknowledged. If a requirement can be read in a small and a large way, look for evidence. If none settles it, ask the user. If they can't settle it either, record an open question for the owner. Don't quietly pick the small reading.
2. Describe the core flow in one line, from the user's first step to the result they need.
3. List everything else in the plan, such as components, interfaces, dependencies, settings, stored data, scenarios and tasks. Ask these questions about each one. The first yes keeps it.
   1. **Requirement:** does a fixed item fail without it?
   2. **Flow:** does the core flow stop before the result without it?
   3. **Risk:** does it prevent a specific failure in something that's already in? Name who is harmed and how. Look at access control, privacy, data loss, input from outside and accessibility. "For security" alone isn't a reason.
   4. **Delivery:** is it needed to ship or check something that's in? Tests, a required migration and its rollback belong here.
4. Leave everything else out. "We might need it later", "it's cleaner" and "it's best practice" aren't reasons. Record what would bring it back.
5. For each item that stays, take the first option that works.
   1. Do a one-off step by hand or with a throwaway script. Recurring manual work needs the owner's agreement.
   2. Use what the codebase already does.
   3. Use the platform, standard library or an installed dependency.
   4. Change an existing component.
   5. Add something new.
6. Back each choice with evidence, such as a file path, a documented limit or a source ID. If you go past an option that looks workable, say which kept item it fails. If you can't, use it.

Follow the repository's own conventions, even when a shorter way exists. A layer that every feature in the codebase has isn't overengineering.

If a fixed item looks excessive, keep it in the plan. Record the smaller version as a proposal for its owner and carry on. Don't contact the owner yourself.

## Checking a finished plan

Judge the files themselves. Read the author's cuts and reasons only after making your own list.

Return `trim` only when you can name the item to remove or the simpler option to use, and show that every kept item still works. Taste, naming and a different but equally large design don't count. If you suspect a simpler way but can't show that it works, record it as a question and don't return `trim`.

Report what to change. Don't edit the plan.

## Checking finished code

Use this when a diff implements a fixed scope. Compare it with the plan if there is one, and with the ticket otherwise.

1. List every component, dependency, public interface, stored data and setting the diff adds. Skip anything smaller, because `test-driven-development` covers simplicity inside the code.
2. Put each one through the workflow questions. One the plan already kept passes, as long as the code didn't grow past what the plan describes. One the plan cut or never mentioned needs its own reason.
3. Apply the same evidence rule as for a plan before you return `trim`.

A `trim` in code is a `major` review finding, because these additions are hard to remove once released. Anchor it to the line that adds the item.

## Specs, OpenSpec and tasks

- **Proposal:** list only capabilities whose behavior changes.
- **Spec:** write one requirement per behavior, with the scenarios its criteria need. Leave unchanged behavior out. Put a cut in OUT scope only if a reader would otherwise expect it.
- **Design:** when the schema makes it optional, skip it unless one of its own conditions applies. Record only decisions that had a real alternative.
- **Tasks:** finish the thinnest complete version of the core flow first, then add the remaining requirements. Fold setup into the first task that needs it. Drop abstraction and cleanup that nothing in the plan needs.

Always write the artifacts the schema requires. A short one is fine.

## Output

Add these fields to the caller's record.

```text
mvp: minimal|trim
core_flow: <first step to result>
kept:
- <addition> | requirement|flow|risk|delivery for <ID or item> | simpler option rejected: <option, and the evidence that it fails>
cut:
- <addition> | use instead: <simpler option, or nothing> | revisit when <event>
proposals:
- <smaller version of a fixed item> | <ID> | <owner>
missing:
- <fixed item or flow step the plan doesn't deliver, or none>
```

Under `kept`, list each new component, dependency, stored data and setting, plus anything kept for a risk. Skip the obvious rest. Return `minimal` when nothing is left to trim. `missing` is separate, because a plan can be both minimal and incomplete.

## Example

Ticket 456 says "AC1: Admins can export a customer as CSV. AC2: Support agents get a 403." The draft has an export service with pluggable formats, a job queue, an export-history table, escaping for cells that start with `=`, and an admin check.

- **Keep** the admin check. AC2 fails without it.
- **Keep** the cell escaping, although the ticket doesn't mention it. A customer could enter a formula as their name, and it would run when an admin opens the file. That's a risk in AC1.
- **Cut** pluggable formats. Revisit when someone asks for a second format.
- **Cut** the queue only after checking the size. If the largest customer has 300 rows and a similar report already returns more in one response, a plain response works. If you can't find the size, make it a question.
- **Cut** the history table. Revisit when an audit requirement appears.
- **Replace** the service with an action on the existing customer controller, if other exports are built that way.

## References

- `references/open-scope.md` — read when the user is still deciding what to build, such as the first version of a product or an untested feature idea.
