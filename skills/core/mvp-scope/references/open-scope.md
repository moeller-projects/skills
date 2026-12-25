# Scoping an idea nobody has tested

An MVP is the smallest version that real users can use, and that shows whether the central assumption is true. Learning comes first. Shipping fast is second.

This doesn't fit when requirements are settled, as in a system replacement, or when mistakes are expensive or dangerous. Suggest delivering in stages instead, and use the fixed-scope workflow for each stage. If the question is only whether or how something can be built, use `prototype`. A prototype gets thrown away, while an MVP is really used.

## Before listing features

Settle these with the user. Propose an answer where the context supports one.

1. **Assumption:** the one belief that sinks the idea if it's wrong, written as a question. "Will people use this at all?" is better than a feature list.
2. **Users:** who will really use it, and how you'll reach them.
3. **Signal:** what you'll observe, the result that counts as yes or no, and when you'll look. Set this before building.
4. **Decision:** what you'll do for each result. Expand, change direction or stop.

## What goes in

Replace the "requirement" question in the workflow with this one: can we still learn the answer without it? If so, leave it out. That includes features the user listed, but show them each cut so they can object. The flow, risk and delivery questions stay the same.

Two things are always in: one flow that works from the interface to stored data, and whatever records the signal. A query on existing data or counting by hand often covers the signal.

Prefer doing a step by hand while there are few users. Say who does it and at what volume that stops working.

If the result still takes months to reach a user, narrow the assumption or the group of users. Don't lower the quality of what's in.

## Output

Put these fields before the usual ones. Mark steps done by hand under `kept`.

```text
assumption: <question>
users: <who, and how you reach them>
signal: <observation, threshold and date>
decision: <yes leads to ..., no leads to ...>
```

## Example

An event invitation tool is listed with event creation, invite links, replies, roles, themes, statistics and several languages.

- **Assumption:** will hosts invite real guests with it instead of a group chat?
- **Signal:** the user sets the numbers, for example 5 of 10 hosts inviting real guests within four weeks.
- **In:** create an event, send a link and record a yes or no. That is the core flow.
- **In:** guests can't see each other's contact details. Strangers would otherwise get private data.
- **By hand:** correct a wrong event date in the database when a host asks.
- **In:** count the hosts whose events have replies, using a query on data the tool already stores.
- **Out:** roles, themes, statistics and languages. Revisit once hosts invite real guests.
