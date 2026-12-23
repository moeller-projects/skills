"""Turn reviewed decisions into exact Toggl requests and check them against the schedule."""

from datetime import datetime, timedelta, timezone
from graphlib import CycleError, TopologicalSorter

from check_day import berlin_zone, timestamp
from matching import ticket_ids


GROUPS = ("split", "overlap", "group")
ROW_FIELDS = {"action", "confidence", "reason", "entry_id", "payload", *GROUPS}
CONTENT = ("description", "project_id", "task_id", "tag_ids", "billable")
TIMES = ("start", "stop", "duration")
PAYLOAD_FIELDS = {*CONTENT, *TIMES, "tag_action", "workspace_id", "user_id", "created_with"}
RUNNING = datetime.max.replace(tzinfo=timezone.utc)


def require(condition, message):
    if not condition:
        raise ValueError(message)


# Schedule

def iso(moment):
    require(not moment.microsecond, "changed times need whole seconds")
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def span(entry):
    start = timestamp(entry["start"])
    stop = RUNNING if entry["stop"] is None else timestamp(entry["stop"])
    require(start <= stop, f"entry {entry.get('id')} stops before it starts")
    return start, stop


def shared(one, two):
    """Seconds that two intervals have in common."""
    return max(0.0, (min(one[1], two[1]) - max(one[0], two[0])).total_seconds())


def days_in(start, end):
    return [start + timedelta(days=offset) for offset in range((end - start).days + 1)]


def applied(entry, payload):
    """The entry as it should look once Toggl has processed the payload."""
    result = {**entry, **{key: value for key, value in payload.items() if key not in ("tag_action", "created_with")}}
    if "tag_action" in payload:
        old, change = set(entry.get("tag_ids") or []), set(payload["tag_ids"])
        result["tag_ids"] = sorted(old | change if payload["tag_action"] == "add" else old - change)
    return result


def normal(field, entry):
    """A comparable value. Toggl may return other spellings of the same content."""
    value = entry.get(field)
    if field in ("start", "stop"):
        return value and timestamp(value)
    if field == "tag_ids":
        return sorted(value or [])
    return (value or "").strip() if field == "description" else value


def overlay(entries, rows):
    """Entries after the changes. New ones are keyed by row ID until Toggl assigns an ID."""
    after = dict(entries)
    for row in rows:
        if row["action"] == "delete":
            del after[row["entry_id"]]
        elif row["action"] == "update":
            after[row["entry_id"]] = applied(after[row["entry_id"]], row["payload"])
        elif row["action"] == "create":
            after[row["id"]] = applied({"id": row["id"]}, row["payload"])
    return after


def row_spans(row, entries):
    """The intervals a row is about: the current one, the proposed one or both."""
    spans = [span(entries[row["entry_id"]])] if "entry_id" in row else []
    if row["action"] in ("create", "update"):
        spans.append(span(applied(entries.get(row.get("entry_id"), {}), row["payload"])))
    return spans


def row_days(row, entries):
    """Berlin days on both sides of a change. A stop at midnight belongs to the prior day."""
    zone, days = berlin_zone(), set()
    for start, stop in row_spans(row, entries):
        last = max(start, stop - timedelta(microseconds=1))
        days.update(days_in(start.astimezone(zone).date(), last.astimezone(zone).date()))
    return days


def group_of(row):
    return next(((field, row[field]) for field in GROUPS if field in row), None)


def grouped(rows):
    groups = {}
    for row in rows:
        if group_of(row):
            groups.setdefault(group_of(row), []).append(row)
    return groups


def obstacles(rows, before):
    """Rows that would add or lengthen an overlap on these entries: {row ID: reason}."""
    old = {key: span(entry) for key, entry in before.items()}
    new = {key: span(entry) for key, entry in overlay(before, rows).items()}
    found = {}
    for row in rows:
        key = row.get("entry_id", row["id"])
        for other, theirs in new.items():
            if key not in new or other == key:
                continue
            known = shared(old[key], old[other]) if key in old and other in old else 0
            if shared(new[key], theirs) > known:
                found.setdefault(row["id"], "would overlap " + (other if isinstance(other, str) else f"entry {other}"))
    for (field, name), members in grouped(rows).items():
        sources = {row["entry_id"] for row in members if "entry_id" in row}
        if field == "group" or not sources:
            continue
        block = min(old[key][0] for key in sources), max(old[key][1] for key in sources)
        for other in old.keys() - sources:
            if shared(block, old[other]):
                found.update({row["id"]: f"entry {other} also overlaps {field} {name}" for row in members})
    return found


def outside(interval, other):
    """The parts of one interval that the other does not cover."""
    if not interval:
        return []
    if not other or not shared(interval, other):
        return [interval]
    left, right = interval
    return [(a, b) for a, b in ((left, other[0]), (other[1], right)) if a < b]


def write_order(rows, entries):
    """Preserve transferred time after each step and keep each group contiguous."""
    units, members, removed, added = {}, {}, {}, {}
    for row in rows:
        if row["action"] == "keep":
            continue
        key = row["id"]
        units[key] = group_of(row) or key
        members.setdefault(units[key], {})[key] = set()
        spans = row_spans(row, entries)
        old = None if row["action"] == "create" else spans[0]
        new = None if row["action"] == "delete" else spans[-1]
        removed[key], added[key] = outside(old, new), outside(new, old)

    # A receiving row must cover the transferred interval before the donor drops it.
    dependencies = {unit: set() for unit in members}
    for donor, lost in removed.items():
        for receiver, gained in added.items():
            if any(shared(a, b) for a in lost for b in gained):
                unit = units[donor]
                if unit == units[receiver]:
                    members[unit][donor].add(receiver)
                else:
                    dependencies[unit].add(units[receiver])

    by_id = {row["id"]: row for row in rows}

    def ordered(graph):
        # Add all nodes before their edges so ties follow preview order across processes.
        sorter = TopologicalSorter(dict.fromkeys(graph, ()))
        for node, predecessors in graph.items():
            sorter.add(node, *predecessors)
        return sorter.static_order()

    try:
        order = [by_id[key] for unit in ordered(dependencies) for key in ordered(members[unit])]
    except CycleError as error:
        cycle = set(error.args[1])
        return [], {key: "no safe write order for this transfer"
                    for key, unit in units.items() if key in cycle or unit in cycle}
    return order, {}


# Decisions

def check_payload(payload, scope):
    unknown = payload.keys() - PAYLOAD_FIELDS
    require(not unknown, f"unsupported payload field {', '.join(sorted(unknown))}")
    for field in ("user", "workspace"):
        require(payload.get(field + "_id", scope[field]) == scope[field], f"payload outside {field} scope")
    description, tags = payload.get("description", ""), payload.get("tag_ids") or []
    require(isinstance(description, str), "description must be text")
    require(len(ticket_ids("toggl", description)) < 2, "one entry names one ticket. Split the block")
    require(type(payload.get("billable", False)) is bool, "billable must be true or false")
    require(isinstance(tags, list), "tag_ids must be an array")
    numbers = [payload[field] for field in ("project_id", "task_id") if payload.get(field) is not None]
    require(all(type(number) is int for number in numbers + tags), "projects, tasks and tags need numeric IDs")


def check_row(row, entries, scope):
    unknown = row.keys() - ROW_FIELDS
    require(not unknown, f"unknown row field {', '.join(sorted(unknown))}")
    action, target, payload = row["action"], row.get("entry_id"), row.get("payload", {})
    groups = [field for field in GROUPS if field in row]
    require(action in ("keep", "update", "create", "delete"), "unknown action")
    require(row["confidence"] in ("low", "medium", "high"), "unknown confidence")
    require(len(groups) < 2, "a row cannot belong to two groups")
    require(all(isinstance(row[field], str) and row[field].strip() for field in groups), "missing group ID")
    if action == "keep":
        require(not groups, "keep rows need no group")
    else:
        require(row["confidence"] != "low", "low confidence requires keep")
        require(str(row.get("reason") or "").strip(), "a change needs a reason that names its evidence")
    if action == "create":
        require("entry_id" not in row, "create cannot target an existing entry")
    else:
        require(type(target) is int and target in entries, f"entry {target} is not in the review range")
        require(action == "keep" or entries[target]["stop"] is not None, f"entry {target} is still running")
    require(isinstance(payload, dict) and (not payload or action in ("create", "update")), "unexpected payload")
    check_payload(payload, scope)


def split_block(members, entries):
    """Cut the source into consecutive portions, equal ones unless every row gives its times."""
    updates = [row for row in members if row["action"] == "update"]
    creates = [row for row in members if row["action"] == "create"]
    require(len(updates) == 1 and creates and len(members) == 1 + len(creates),
            "a split needs one update and at least one create")
    source = entries[updates[0]["entry_id"]]
    start, stop = span(source)
    timed = [row for row in members if row["payload"].keys() & {"start", "stop"}]
    require(len(timed) in (0, len(members)), "give times for every portion of a split or for none")
    if not timed:
        size = timedelta(seconds=(stop - start).total_seconds() // len(members))
        for index, row in enumerate(members):
            end = stop if row is members[-1] else start + (index + 1) * size
            row["payload"].update(start=iso(start + index * size), stop=iso(end))
    cursor = start
    for left, right, row in sorted(((*span({**source, **row["payload"]}), row) for row in members),
                                   key=lambda part: part[:2]):
        require(left == cursor < right, "split must partition the source without gaps or overlaps")
        row["payload"].update(start=iso(left), stop=iso(right))
        cursor = right
    require(cursor == stop, "split must partition the entire source")
    for row in creates:
        payload = row["payload"]
        if payload.setdefault("project_id", source.get("project_id")) == source.get("project_id"):
            payload.setdefault("task_id", source.get("task_id"))
        payload.setdefault("tag_ids", source.get("tag_ids"))
        payload.setdefault("billable", source.get("billable"))


def meet_in_the_middle(members, entries):
    """Move every inner boundary of crossing neighbours to the middle of their overlap."""
    require(len(members) > 1 and all(row["action"] == "update" for row in members),
            "an overlap repair needs two or more updates")
    members = sorted(members, key=lambda row: span(entries[row["entry_id"]]))
    spans = [span(entries[row["entry_id"]]) for row in members]
    bounds = [spans[0][0]]
    for index in range(1, len(spans)):
        (first, left_stop), (right_start, last) = spans[index - 1], spans[index]
        require(first < right_start < left_stop < last, "an overlap repair needs crossing neighbours")
        require(index < 2 or spans[index - 2][1] <= right_start, "three entries overlap at the same time")
        seconds = (left_stop - right_start).total_seconds()
        require(seconds.is_integer(), "an overlap repair needs whole seconds")
        bounds.append(right_start + timedelta(seconds=seconds // 2))
    bounds.append(spans[-1][1])
    for index, row in enumerate(members):
        wanted = bounds[index], bounds[index + 1]
        proposed = span({**entries[row["entry_id"]], **row["payload"]})
        require(proposed == wanted or not row["payload"].keys() & {"start", "stop"},
                "an overlap repair must share the midpoint and keep the outer boundaries")
        row["payload"].update(start=iso(wanted[0]), stop=iso(wanted[1]))


def finish(row, entries, scope):
    """Spell out the whole request, so the preview shows everything that will change."""
    payload, entry = row["payload"], entries.get(row.get("entry_id"), {})
    if entry:
        require(("tag_ids" in payload) == ("tag_action" in payload)
                and payload.get("tag_action", "add") in ("add", "delete"),
                "changing tags needs tag_ids and tag_action add or delete")
    else:
        missing = {"description", "project_id", "billable", "start", "stop"} - payload.keys()
        require(not missing, f"a new entry must state {', '.join(sorted(missing))}")
        require("tag_action" not in payload, "tag_action is for existing entries")
        require(type(payload["billable"]) is bool, "billable must be true or false")
        payload.update(task_id=payload.get("task_id"), tag_ids=payload.get("tag_ids") or [],
                       created_with="reconcile-toggl")
    after = applied(entry, payload)
    start, stop = span(after)
    seconds = (stop - start).total_seconds()
    require(seconds > 0, "proposed time must have positive duration")
    require(type(payload.get("duration", 0)) is int and payload.get("duration", seconds) == seconds,
            "duration must match the proposed interval in seconds")
    require(after.get("project_id") is not None or after.get("task_id") is None,
            "a project-linked task requires a project. Clear task_id with project_id")
    require("task_id" in payload or after.get("project_id") == entry.get("project_id")
            or entry.get("task_id") is None, "a new project needs its own task_id or null")
    for field in TIMES:
        payload.pop(field, None)
    if not entry or (start, stop) != span(entry):
        # Toggl does not document what a lone start or stop does to the other two fields.
        payload.update(start=iso(start), stop=iso(stop), duration=int(seconds))
    if entry:
        for field in CONTENT:
            if field in payload and normal(field, after) == normal(field, entry):
                del payload[field]
        if "tag_ids" not in payload:
            payload.pop("tag_action", None)
        if not payload.keys() & {*CONTENT, *TIMES}:
            require("overlap" in row, f"the update of entry {entry['id']} changes nothing. Use keep")
            # Rounding a one-second midpoint can leave a neighbour unchanged.
            # It still participates in group approval, protection and drift checks.
            row["action"] = "keep"
            del row["payload"]
            return
    payload["workspace_id"] = scope["workspace"]


def complete(rows, entries, scope, start, end):
    """Validate the decisions, compute the requests and number the rows in chronological order."""
    require(isinstance(rows, list), "rows must be an array")
    result, targets = [], set()

    def checked(where, action, *args):
        try:
            action(*args)
        except KeyError as error:
            raise ValueError(f"{where}: missing {error}") from None
        except ValueError as error:
            raise ValueError(f"{where}: {error}") from None
    for index, row in enumerate(rows):
        checked(f"rows[{index}]", check_row, row, entries, scope)
        require(row.get("entry_id") not in targets, f"rows[{index}]: expected one row per existing entry")
        row = dict(row, id=f"rows[{index}]")
        if row["action"] in ("create", "update"):
            row["payload"] = dict(row.get("payload", {}))
        if "entry_id" in row:
            targets.add(row["entry_id"])
        result.append(row)
    for (field, name), members in grouped(result).items():
        if field != "group":
            checked(f"{field} {name}", split_block if field == "split" else meet_in_the_middle, members, entries)
    changes = [row for row in result if row["action"] != "keep"]
    for row in changes:
        if row["action"] != "delete":
            checked(row["id"], finish, row, entries, scope)
        days = row_days(row, entries)
        require(start <= min(days) and max(days) <= end, f"{row['id']}: change reaches outside the review range")
    blocked = obstacles(changes, entries)
    require(not blocked, "; ".join(f"{key}: {reason}" for key, reason in blocked.items()))
    result.sort(key=lambda row: row_spans(row, entries)[-1][0])
    for number, row in enumerate(result, 1):
        row["id"] = f"R{number}"
    return result
