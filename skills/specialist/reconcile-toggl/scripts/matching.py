"""Find typed ticket IDs and join activity with tracked time per Berlin day."""

from datetime import date, timedelta
import re

from check_day import berlin_zone, check_day, day_bounds, timestamp


WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
TICKET = re.compile(r"(?:FD)?#[1-9][0-9]*")
WORK_ITEM = re.compile(r"(?<![\w#&])(AB)?#([1-9][0-9]*)\b", re.I)
FRESHDESK = re.compile(r"(?<![\w#])(?:FD|Freshdesk)(?:[\s-]*ticket)?\s*#\s*([1-9][0-9]*)\b", re.I)
# "PR #1", "PRs #1 and #2", "pull request (#1)", "PR no. #1"
PULL_REQUEST = re.compile(
    r"\b(?:PRs?|(?:pull|merge)[\s-]*requests?)(?:\s*[:(]\s*|-|\s+)?(?:(?:no|nr|number)\.?\s*)?"
    r"#[0-9]+(?:(?:\s*[,&+/]\s*|\s+(?:and|und)\s+)#[0-9]+)*", re.I)


def ticket_ids(source, text):
    """Typed IDs in order of appearance. Pull request numbers never count as tickets."""
    if source not in ("commit", "toggl"):
        raise ValueError("source must be commit or toggl")

    def blank(match):
        return " " * len(match[0])
    found = [(match.start(), "FD#" + match[1]) for match in FRESHDESK.finditer(text)]
    for match in WORK_ITEM.finditer(FRESHDESK.sub(blank, PULL_REQUEST.sub(blank, text))):
        if source == "commit" or not match[1]:
            found.append((match.start(), "#" + match[2]))
    return list(dict.fromkeys(label for _, label in sorted(found)))


def hours_on(day, hours):
    """Working intervals of a date. A date key overrides its weekday."""
    return hours.get(day.isoformat(), hours.get(WEEKDAYS[day.weekday()], []))


def longest_working_day(hours):
    def minutes(value):
        return int(value[:2]) * 60 + int(value[3:5])
    totals = [sum(minutes(stop) - minutes(start) for start, stop in intervals) for intervals in hours.values()]
    return timedelta(minutes=max(totals, default=0))


def match_day(day, entries, events, hours):
    """Compare one day. Entries are {ID: record}, events are the activity of that day."""
    records = [{"id": key, "start": entry["start"], "stop": entry["stop"]} for key, entry in entries.items()]
    check = check_day(day.isoformat(), hours_on(day, hours), records)
    first, last = day_bounds(day, berlin_zone())
    limit, too_long = longest_working_day(hours), []
    tickets, no_ticket, several_tickets, mentioned = {}, [], {}, set()

    def ticket(label):
        return tickets.setdefault(label, {"seconds": 0, "entries": [], "events": 0})
    for key in check["order"] + check["zero_length"] + check["unfinished"]:
        entry, seconds = entries[key], 0
        if entry["stop"] is not None:
            start, stop = timestamp(entry["start"]), timestamp(entry["stop"])
            seconds = max(0.0, (min(stop, last) - max(start, first)).total_seconds())
            if limit and stop - start > limit:
                too_long.append(key)
        labels = ticket_ids("toggl", entry.get("description") or "")
        if len(labels) == 1:
            ticket(labels[0])["entries"].append(key)
            ticket(labels[0])["seconds"] += seconds
        elif labels:
            several_tickets[key] = labels
            if seconds > 0:
                mentioned.update(labels)
        else:
            no_ticket.append(key)
    for event in events:
        if event["ticket"]:
            ticket(event["ticket"])["events"] += 1
    del check["order"]
    return {"day": day.isoformat(), **check, "longer_than_a_working_day": too_long, "tickets": tickets,
            "activity_without_time": [label for label, item in tickets.items()
                                      if item["events"] and not item["seconds"] and label not in mentioned],
            # Azure DevOps never shows activity for a Freshdesk ticket.
            "time_without_activity": [label for label, item in tickets.items()
                                      if item["seconds"] and not item["events"] and not label.startswith("FD")],
            "no_ticket": no_ticket, "several_tickets": several_tickets,
            "unassigned_activity": [event["source"] for event in events if not event["ticket"]]}


def match(days, entries, events, hours):
    for key in hours:
        if key not in WEEKDAYS:
            date.fromisoformat(key)
    by_day = {day: [] for day in days}
    outside = 0
    for event in events:
        if event["ticket"] is not None and not TICKET.fullmatch(event["ticket"]):
            raise ValueError(f"ticket {event['ticket']!r} must look like #12 or FD#34, or be null")
        day = timestamp(event["at"]).astimezone(berlin_zone()).date()
        if day in by_day:
            by_day[day].append(event)
        else:
            outside += 1
    return {"days": [match_day(day, entries, by_day[day], hours) for day in days], "events_outside_range": outside}
