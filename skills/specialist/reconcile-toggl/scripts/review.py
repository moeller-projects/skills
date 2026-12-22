#!/usr/bin/env python3
"""Check review records locally. Reads JSON on stdin. Never contacts a service."""

import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from check_day import berlin_zone, timestamp


PAYLOAD_FIELDS = {
    "workspace_id", "user_id", "created_with", "description", "project_id", "task_id",
    "tag_ids", "tag_action", "billable", "start", "stop", "duration",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def item_ids(source, text, system="ado"):
    require(source in ("commit", "toggl"), "source must be commit or toggl")
    require(system in ("ado", "freshdesk"), "system must be ado or freshdesk")
    if system == "freshdesk":
        return list(dict.fromkeys(int(match[1]) for match in
                    re.finditer(r"(?<![\w#])FD#([1-9][0-9]*)\b", text, re.I)))
    ids = []
    for match in re.finditer(r"(?<![\w#])(AB)?#([1-9][0-9]*)\b", text, re.I):
        if match[1] and source != "commit":
            continue
        if re.search(r"\b(?:PR|pull[\s-]+request)\s*:?\s*$", text[:match.start()], re.I):
            continue
        ids.append(int(match[2]))
    return list(dict.fromkeys(ids))


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False).encode("utf-8")


def private_copy(path, raw):
    require(not re.search(rb'"(?:api_token|access_token|authorization|password|token|pat)":', raw, re.I),
            "remove credential fields before saving")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(raw)
    require(path.read_bytes() == raw, "local record verification failed")


def entry_index(entries, scope):
    require(isinstance(entries, list), "entries must be an array")
    result = {}
    for entry in entries:
        key = entry["id"]
        require(type(key) is int and key > 0 and key not in result, "invalid or duplicate entry ID")
        for field in ("user", "workspace"):
            require(entry[field + "_id"] == scope[field], f"entry outside {field} scope")
        result[key] = entry
    return result


def interval(entry):
    return timestamp(entry["start"]), timestamp(entry["stop"])


def affected_days(row, entries, zone):
    """Include both sides of a move. A stop at midnight belongs to the prior day."""
    original = entries.get(row.get("entry_id"))
    records = [original] if original else []
    if row["action"] in ("update", "create"):
        records.append({**(original or {}), **row["payload"]})
    days = set()
    for record in records:
        start, stop = interval(record)
        require(stop >= start, "reversed interval in proposal")
        day = start.astimezone(zone).date()
        last = max(start, stop - timedelta(microseconds=1)).astimezone(zone).date()
        for offset in range((last - day).days + 1):
            days.add((day + timedelta(days=offset)).isoformat())
    return days


def validate_split(members, entries):
    updates = [row for row in members if row["action"] == "update"]
    creates = [row for row in members if row["action"] == "create"]
    require(len(updates) == 1 and creates and len(members) == len(creates) + 1,
            "each split needs one update and at least one create")
    source = entries[updates[0]["entry_id"]]
    parts = [interval({**source, **updates[0]["payload"]})]
    parts.extend(interval(row["payload"]) for row in creates)
    cursor, end = interval(source)
    for start, stop in sorted(parts):
        require(start == cursor and start < stop, "split must partition the source without gaps or overlaps")
        cursor = stop
    require(cursor == end, "split must partition the entire source")


def validate_overlap(members, entries):
    require(len(members) == 2 and all(row["action"] == "update" for row in members),
            "each overlap repair needs exactly two updates")
    left, right = sorted(members, key=lambda row: interval(entries[row["entry_id"]])[0])
    first, left_end = interval(entries[left["entry_id"]])
    right_start, last = interval(entries[right["entry_id"]])
    require(first < right_start < left_end < last, "overlap repair needs two crossing intervals")
    seconds = (left_end - right_start).total_seconds()
    require(seconds.is_integer(), "overlap midpoint needs whole-second overlap precision")
    middle = right_start + timedelta(seconds=int(seconds) // 2)
    require(interval({**entries[left["entry_id"]], **left["payload"]}) == (first, middle) and
            interval({**entries[right["entry_id"]], **right["payload"]}) == (middle, last),
            "overlap repair must share the midpoint and preserve outer boundaries")
    others = {key: value for key, value in entries.items()
              if key not in (left["entry_id"], right["entry_id"])}
    require(not occupied((first, last), others), "overlap repair conflicts with other entries")


def validate_rows(rows, entries, start, end, scope):
    require(isinstance(rows, list), "rows must be an array")
    seen, targets, groups = set(), set(), {}
    zone = berlin_zone()
    for row in rows:
        key, action = row["id"], row["action"]
        require(re.fullmatch(r"\d{4}-\d\d-\d\d/R[1-9][0-9]*", key) and key not in seen,
                "expected unique YYYY-MM-DD/R1 style row IDs")
        require(start <= date.fromisoformat(key[:10]) <= end, "row outside review range")
        seen.add(key)
        require(action in ("keep", "update", "create", "delete"), "unknown action")
        require(row["confidence"] in ("low", "medium", "high"), "unknown confidence")
        require(action == "keep" or row["confidence"] != "low", "low confidence requires keep")
        target = row.get("entry_id")
        if action == "create":
            require(target is None, "create cannot target an existing entry")
        else:
            require(type(target) is int and target in entries and target not in targets,
                    "expected one row per existing entry")
            targets.add(target)
        if action in ("create", "update"):
            payload = row.get("payload")
            require(isinstance(payload, dict) and payload, "missing reviewed payload")
            require(payload.keys() <= PAYLOAD_FIELDS, "unsupported time-entry payload field")
            for field in ("user", "workspace"):
                value = payload.get(field + "_id", scope[field])
                require(type(value) is int and value == scope[field],
                        f"payload outside {field} scope")
            proposed = {**entries.get(target, {}), **payload}
            require(proposed.get("project_id") is not None or proposed.get("task_id") is None,
                    "a project-linked task requires a project; clear task_id with project_id")
            left, right = interval(proposed)
            require(left < right, "proposed time must have positive duration")
            if "duration" in payload:
                require(type(payload["duration"]) is int and payload["duration"] == (right - left).total_seconds(),
                        "payload duration must match the reviewed interval in seconds")
        if action != "keep":
            days = affected_days(row, entries, zone)
            require(key[:10] in days and start.isoformat() <= min(days) and max(days) <= end.isoformat(),
                    "row date mismatch or change outside review range")
        require(not ("split" in row and "overlap" in row), "a row cannot belong to both split and overlap groups")
        for field in ("split", "overlap"):
            if field in row:
                require(isinstance(row[field], str) and row[field].strip(), f"missing {field} ID")
                groups.setdefault((field, row[field]), []).append(row)
    for (field, _), members in groups.items():
        (validate_split if field == "split" else validate_overlap)(members, entries)


def save(folder, data, first):
    start, end = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    require(start <= end and (not first or start == end), "invalid range or first review exceeds one day")
    require(data["org"].strip() and data["preview"].strip(), "missing organization or exact preview")
    validate_rows(data["rows"], entry_index(data["entries"], data), start, end, data)
    record = {key: data[key] for key in ("workspace", "user", "org", "from", "to", "entries", "rows", "preview")}
    record.update(first_run=first, saved_at=datetime.now(timezone.utc).isoformat())
    raw = encode(record)
    review = ("first-" if first else "review-") + hashlib.sha256(raw).hexdigest()
    private_copy(folder / (review + ".json"), raw)
    return {"review": review, "first_run": first}


def load(folder, review, scope):
    require(re.fullmatch(r"(?:first|review)-[a-f0-9]{64}", review), "invalid review ID")
    raw = (folder / (review + ".json")).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == review.split("-")[1], "review changed since preview")
    record = json.loads(raw)
    require(record["first_run"] == review.startswith("first-") and
            all(record[key] == scope[key] for key in ("workspace", "user")), "wrong review scope")
    return record


def selection(rows, approval, record):
    allowed = {"all", "days", "rows", "deletes"}
    require(isinstance(approval, dict) and set(approval) <= allowed and type(approval.get("all", False)) is bool,
            "invalid approval fields")
    for field in ("rows", "days", "deletes"):
        require(isinstance(approval.get(field, []), list), "approval selectors must be arrays")
    keys = {row["id"] for row in rows}
    deletes = {row["id"] for row in rows if row["action"] == "delete"}
    explicit = set(approval.get("deletes", []))
    require(explicit <= deletes, "delete approval must name delete rows")
    days = set(approval.get("days", []))
    selected = set(approval.get("rows", []))
    require(selected <= keys and all(record["from"] <= day <= record["to"]
                                    and day == date.fromisoformat(day).isoformat() for day in days),
            "unknown approval target")
    if approval.get("all"):
        selected = keys
    return (selected - deletes) | explicit, days


def occupied(span, fresh, exclude=None):
    start, stop = span
    for key, entry in fresh.items():
        if key == exclude:
            continue
        left = timestamp(entry["start"])
        if left < stop and (entry["stop"] is None or timestamp(entry["stop"]) > max(start, left)):
            return True
    return False


def prepare(folder, data, record):
    require(not record["first_run"], "first review is permanently read-only")
    rows = record["rows"]
    selected, days = selection(rows, data["approval"], record)
    original = entry_index(record["entries"], record)
    validate_rows(rows, original, date.fromisoformat(record["from"]), date.fromisoformat(record["to"]), record)
    fresh = entry_index(data["entries"], record)
    zone = berlin_zone()
    skipped, groups = {}, {}
    for row in rows:
        key, target = row["id"], row.get("entry_id")
        for field in ("split", "overlap"):
            if field in row:
                groups.setdefault((field, row[field]), []).append(row)
        if row["action"] == "keep":
            continue
        if key not in selected:
            if key[:10] not in days or row["action"] == "delete":
                continue
            selected.add(key)
            if not affected_days(row, original, zone) <= days:
                skipped[key] = "day approval does not cover the full change"
        if target is not None and encode(fresh.get(target)) != encode(original[target]):
            skipped[key] = "changed or missing since review"
        if row["action"] == "create" and "split" not in row and occupied(interval(row["payload"]), fresh):
            skipped[key] = "create conflicts with existing time"

    order = []
    for row in rows:
        key = row["id"]
        field = next((name for name in ("split", "overlap") if name in row), None)
        if field:
            members = groups.pop((field, row[field]), [])
            keys = {member["id"] for member in members}
            if not keys & selected:
                continue
            sources = {r["entry_id"] for r in members if r.get("entry_id") is not None}
            spans = [interval(original[source]) for source in sources]
            span = min(left for left, _ in spans), max(right for _, right in spans)
            others = {target: value for target, value in fresh.items() if target not in sources}
            if not keys <= selected or keys.intersection(skipped) or occupied(span, others):
                for member in keys & selected:
                    skipped.setdefault(member, f"incomplete, stale or conflicting {field}")
                continue
            if field == "split":
                ordered = sorted(members, key=lambda r: r["action"] == "update")
            else:
                ordered = sorted(members, key=lambda r: interval(original[r["entry_id"]])[0])
            order.extend(r["id"] for r in ordered)
        elif key in selected and key not in skipped and row["action"] != "keep":
            order.append(key)

    backup = None
    if order:
        now = datetime.now(timezone.utc)
        path = folder / now.strftime("toggl-backup-%Y%m%dT%H%M%S%fZ.json")
        snapshot = {key: record[key] for key in ("workspace", "user", "from", "to")}
        snapshot.update(entries=data["entries"], captured_at=now.isoformat(), review=data["review"])
        private_copy(path, encode(snapshot))
        backup = str(path)
    return {"order": order, "skipped": skipped, "backup": backup}


def run(command, data):
    if command == "ids":
        return {"ids": item_ids(data["source"], data["text"], data.get("system", "ado"))}
    require(all(type(data[key]) is int and data[key] > 0 for key in ("workspace", "user")),
            "workspace and user must be positive integer IDs")
    folder = Path.home() / ".reconcile-toggl" / f"{data['workspace']}-{data['user']}"
    if command in ("status", "save"):
        previous = next(folder.glob("first-*.json"), None)
        if previous:
            load(folder, previous.stem, data)
        if command == "status":
            return {"first_run": previous is None, "directory": str(folder)}
        return save(folder, data, previous is None)
    record = load(folder, data["review"], data)
    return record if command == "load" else prepare(folder, data, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="""\
ids      {"source":"toggl","text":"PR #12 for #34"} or source "commit"
         system defaults to "ado"; use "freshdesk" for explicit FD#4377 IDs.
         Bare numbers are untyped candidates, never inferred by digit count.
All other commands need {"workspace":10,"user":11} plus the fields below.
status   Check for a completed first review. No extra fields.
save     org, from, to, entries, preview and rows. Writes a private review JSON.
         Rows may share a split ID or an overlap ID (two midpoint updates), never both.
load     review ID. Output contains private data, pipe to local processing only.
prepare  review ID, fresh entries, approval e.g. {"rows":["2026-03-30/R1"]}.
         Creates a local backup for selected changes. Never grants permission.
Example: python3 scripts/review.py status < scope.json
Payload fields: """ + ", ".join(sorted(PAYLOAD_FIELDS)))
    parser.add_argument("command", choices=("ids", "status", "save", "load", "prepare"))
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.command, json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        print(f"Review blocked ({exc}). Check the scope and input against --help.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
