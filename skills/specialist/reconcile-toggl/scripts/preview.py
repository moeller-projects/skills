"""Render the proposal from the stored requests, so the table cannot differ from what is sent."""

from datetime import date, timezone

from changes import CONTENT, GROUPS, applied, days_in, overlay, row_days, span
from check_day import berlin_zone, check_day, timestamp


COLUMNS = ("Row", "Current entry", "Proposed entry", "Action", "Reason and evidence", "Confidence")


def daily(entries, start, end):
    """Totals and conflicts per Berlin day."""
    records = [{"id": key, "start": entry["start"], "stop": entry["stop"]} for key, entry in entries.items()]
    return {day.isoformat(): check_day(day.isoformat(), [], records) for day in days_in(start, end)}


def length(seconds):
    minutes, rest = divmod(int(abs(seconds)), 60)
    return f"{minutes // 60}:{minutes % 60:02}" + (f":{rest:02}" if rest else "") + " h"


def difference(before, after):
    if before == after:
        return f"{length(before)} (unchanged)"
    return f"{length(before)} → {length(after)} ({'+' if after > before else '−'}{length(after - before)})"


def clock(entry, day):
    """Berlin time. Dates appear when they differ from the table, offsets twice when the clock changes."""
    def show(moment):
        time = moment.strftime("%H:%M:%S" if moment.second else "%H:%M")
        return time if moment.date() == day else f"{moment.date()} {time}"
    zone = berlin_zone()
    start = timestamp(entry["start"]).astimezone(zone)
    offset = start.isoformat()[-6:]
    if entry["stop"] is None:
        return f"{show(start)} {offset}, still running"
    stop = timestamp(entry["stop"]).astimezone(zone)
    elapsed = stop.astimezone(timezone.utc) - start.astimezone(timezone.utc)
    first = f"{show(start)} {offset}" if stop.utcoffset() != start.utcoffset() else show(start)
    return f"{first}–{show(stop)} {stop.isoformat()[-6:]}, {length(elapsed.total_seconds())}"


def content(entry, fields, names):
    """Readable field values. Names are known when the entries were read with meta=true."""
    result = []
    for field in fields:
        value, kind = entry.get(field), field[:-3]
        if field == "description":
            result.append(f'"{value}"' if value else "no description")
        elif field == "billable":
            result.append("billable" if value else "not billable")
        elif field == "tag_ids":
            result.append("tags " + (", ".join(map(str, value)) if value else "none"))
        else:
            name = names.get((kind, value))
            result.append(f"{kind} {'none' if value is None else f'{name} ({value})' if name else value}")
    return result


def table_line(day, entry, row, names):
    action = row["action"]
    changed = [field for field in CONTENT if field in row.get("payload", {})]
    current, proposed = ["none"], ["unchanged"]
    if entry:
        shown = dict.fromkeys(("description", *changed))
        current = [f"ID {entry['id']}", clock(entry, day), *content(entry, shown, names)]
    if action == "delete":
        proposed = ["deleted. Restoring it from the backup would create a new ID"]
    elif action != "keep":
        after = applied(entry or {}, row["payload"])
        proposed = ([clock(after, day)] if "start" in row["payload"] else []) + content(after, changed, names)
    group = [f"{field} {row[field]}" for field in GROUPS if field in row]
    cells = (row.get("id", "—"), "; ".join(current), "; ".join(proposed), ", ".join([action, *group]),
             row.get("reason") or "No change proposed", row["confidence"])
    return "| " + " | ".join(" ".join(str(cell).split()).replace("|", "\\|") for cell in cells) + " |"


def render(data, entries, rows, first):
    """The complete preview in Markdown. Days are the start days in Berlin."""
    start, end = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    changes = [row for row in rows if row["action"] != "keep"]
    before, after = daily(entries, start, end), daily(overlay(entries, changes), start, end)
    names = {(kind, entry[f"{kind}_id"]): entry[f"{kind}_name"] for entry in entries.values()
             for kind in ("project", "task") if entry.get(f"{kind}_name")}
    targets = {row.get("entry_id") for row in rows}
    items = [(entry, {"action": "keep", "confidence": "low"}) for key, entry in entries.items() if key not in targets]
    items += [(entries.get(row.get("entry_id")), row) for row in rows]
    lines = [f"{data['org']} and Toggl workspace {data['workspace']}, {start} to {end}, Europe/Berlin",
             "", data["notes"].strip()]
    for day in days_in(start, end):
        old, new = before[day.isoformat()], after[day.isoformat()]
        totals = [difference(old[key], new[key]) for key in ("logged_seconds", "covered_seconds")]
        lines += ["", f"### {day:%A} {day}", "", f"Logged {totals[0]}, unique time {totals[1]}."]
        flags = {"Overlaps left unresolved": [f"{one} and {two}" for one, two in new["overlaps"]],
                 "Still running and not counted": new["unfinished"], "Zero seconds": new["zero_length"]}
        for label, found in flags.items():
            if found:
                lines.append(f"{label}: {', '.join(map(str, found))}.")
        shown = []
        present = set(old["order"] + old["zero_length"] + old["unfinished"])
        for entry, row in items:
            home = max(start, timestamp((entry or row["payload"])["start"]).astimezone(berlin_zone()).date())
            if home == day or (row["action"] == "keep" and entry["id"] in present):
                target = applied(entry or {}, row["payload"]) if row["action"] in ("create", "update") else entry
                shown.append((span(target)[0], table_line(day, entry, row, names), row.get("id", "")))
        visitors = [row["id"] for row in changes if day in row_days(row, entries) and row["id"] not in
                    {listed for _, _, listed in shown}]
        if visitors:
            lines.append(f"Also changed by {', '.join(visitors)}, listed under another day.")
        if shown:
            lines += ["", "| " + " | ".join(COLUMNS) + " |", "| --- " * len(COLUMNS) + "|"]
            lines += [line for _, line, _ in sorted(shown)]
        elif not visitors:
            lines += ["", "No changes proposed."]
    if first:
        lines += ["", "This first review is read-only and can never be applied."]
    elif changes:
        lines += ["", "Approve everything, whole days or single rows. Each deletion must be named by its row."]
        if any(field in row for row in changes for field in GROUPS):
            lines.append("Approve every row of a split, overlap or group together, including unchanged neighbours. "
                         "Only changes are sent, one at a time. An interruption can leave a temporary overlap.")
    return "\n".join(lines)
