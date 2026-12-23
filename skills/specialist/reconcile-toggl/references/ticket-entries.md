# Ticket rules

## Labels

- Each entry names one ticket and a short subject: `#1234 Fix login` for Azure,
  `FD#567 Login fails` for Freshdesk. This also holds for alternative drafts. Do
  not group time by client, project or activity.
- Use one entry per ticket and uninterrupted block.
- The prefix decides the system, never the number of digits.
- A leading bare number such as `1234 Fix login` is a candidate. Verify its system
  and existence, then propose only the prefix.
- An entry without a ticket can take one if it names an exact identifier, such as
  an order number, that a fetched ticket also names in the same context. The same
  customer, a similar title or a close time is not enough.
- A Freshdesk ID needs support from a fetched work item or authorized Freshdesk
  data. Say which one. A mention in Azure is not a look at the Freshdesk ticket.
- Otherwise keep the description and list the entry as unassigned. Meetings need
  no ticket.
- A new label says nothing about duration or about who did the work.

## Project, task and billing

- A confirmed "no project" is a choice, not a gap. Clear the task with it and keep
  the billable flag unless the user also decides that.
- Past entries only suggest a mapping. The user's classification wins, for example
  Code Review for work on their own PR. Check that project and task exist before
  offering them. A task belongs to exactly one project.
- Apply a one-time correction only to the entries it was made for.

## Several tickets in one block

Split a block only if the user or direct evidence confirms that it covers all of
these tickets. A link between two tickets is no such proof. Two tickets for one
case, such as an Azure item and its Freshdesk ticket, still get separate portions.

Use one `update` for the existing entry and one `create` per further ticket, in
time order and with the same `split`. Leave out times for equal portions, or give
them for every portion if the user named an allocation. List project, task or
billing only where a portion differs. A block that overlaps another entry stays
pending until the overlap is resolved.

## Overlaps

Repairing an overlap lowers the logged total, so ask for the convention first. An
agreed equal split does not answer that question. For the midpoint convention give
the updates of all entries in the chain the same `overlap` and no times. Cases with
nested or running entries, or three at the same time, stay pending.

The midpoint rounds down to the whole second. A one-second overlap can leave one
neighbour unchanged. The preview marks it `keep`. Include it when approving the
group and check its protections and freshness, but send no request for it.

Use `group` for other changes that only make sense together, such as moving the
boundary between two entries.
