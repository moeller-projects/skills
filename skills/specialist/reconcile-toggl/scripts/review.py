#!/usr/bin/env python3
"""Match, propose, prepare and verify Toggl changes from local JSON. Never contacts a service."""

import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from changes import (CONTENT, complete, days_in, group_of, grouped, iso, normal, obstacles, overlay,
                     require, row_days, row_spans, shared, span, write_order)
from check_day import berlin_zone, day_bounds, read_json
from matching import match, ticket_ids
from preview import daily, render


FORMAT = 3
LOOKBACK = timedelta(days=42)  # Finds long entries that began before the review and reach into it.
HISTORY = timedelta(days=88)  # Toggl lists entries for the last three months.
RESPONSE_LIMIT = 1000  # Toggl cuts longer lists off.
PROFILE = ("user_name", "user_avatar_url")
CREDENTIAL = re.compile(rb'"(?:api_token|access_token|authorization|password|token|pat)":', re.I)
HELP = """\
Input is one JSON object, from FILE or stdin. "entries" and "events" take records
or paths of saved service responses. Pass responses as they are: duplicates, other
workspaces and entries outside the range are dropped here.
Use a path or nested array per page. A flat array counts as a single response.

ids      {"source":"toggl","texts":["#12 Login","FD#34 and PR #5"]}, source toggl or
         commit (also reads AB#12). Returns typed IDs for each text.
All other commands also need "workspace":10 and "user":11.
status   Optional from, to. Returns first_run, range, UTC bounds, Toggl query, the
         settings of the latest review and recent review IDs.
match    from, to, entries, events, hours. Compares each Berlin day.
         events  [{"at":"2026-03-30T09:12:33.1234567Z","ticket":"#12","source":"commit 1a2b3c"}]
                 ticket null when unassigned, source then also names the reason
         hours   {"mon":[["08:00","18:00"]],"2026-04-03":[]}, dates override weekdays
save     from, to, org, entries, rows, notes and optional settings (any confirmed
         choices as JSON). Computes the requests, stores them and prints the preview.
         rows    {"action":"update","entry_id":42,"payload":{"description":"#12 Login"},
                  "confidence":"high","reason":"..."}
                 action keep, update, create or delete. payload holds changed fields only:
                 description, project_id, task_id, billable, start, stop, tag_ids with
                 tag_action add or delete. A create needs description, project_id,
                 billable, start and stop.
         "split":"A" on one update and its creates, in time order. Without times the
                 portions are equal. Creates inherit project, task, tags and billable.
         "overlap":"B" on the updates of two or more crossing neighbours, without times,
                 moves each shared boundary to the middle.
         "group":"C" on other changes that must only be applied together.
load     review. Prints a saved preview again.
prepare  review, entries (fresh read), approval, optional protected.
         approval   {"all":true}, {"days":["2026-03-30"]}, {"rows":["R1"]}, plus
                    {"deletes":["R2"]} for each deletion approved by row
         protected  entry IDs and dates that must not change, e.g. [42,"2026-03-31"]
         Writes a backup and previews the steps. Use recheck before each write.
         loses_time lists days where the
         approved part removes tracked time that the full proposal would have kept.
recheck  review, backup, entries (new range read), protected (fresh list), done.
         Before every write, check the next step against the results so far.
         done maps confirmed rows to service IDs, e.g. {} then {"R2":9001}.
verify   review, backup, entries (final read), done, optional failed and uncertain
         row ID arrays. Compares with the approved rows, including skipped changes.
"""


# Private records

def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False).encode("utf-8")


def store(path, raw):
    """Write privately. The final name appears only once the content is complete."""
    require(not CREDENTIAL.search(raw), "remove credential fields before saving")
    for folder in (path.parent.parent, path.parent):
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    with open(partial, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(raw)
    require(partial.read_bytes() == raw, "local record verification failed")
    os.replace(partial, path)


def load(folder, review, scope):
    require(re.fullmatch(r"(?:first|review)-[a-f0-9]{12,64}", review), "invalid review ID")
    path = folder / (review + ".json")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest().startswith(review.split("-")[1]),
            f"{path} changed after it was saved. Ask the user to move it away, then review again")
    record = json.loads(raw)
    require(record["first_run"] == review.startswith("first-") and
            all(record[key] == scope[key] for key in ("workspace", "user")), "wrong review scope")
    return record


def saved_reviews(folder, scope):
    """Newest first. A damaged first review stops the run, a damaged later one is left out."""
    result = []
    for path in [*folder.glob("first-*.json"), *folder.glob("review-*.json")]:
        try:
            result.append((path.stem, load(folder, path.stem, scope)))
        except ValueError:
            if path.name.startswith("first-"):
                raise
    return sorted(result, key=lambda item: item[1]["saved_at"], reverse=True)


# Input

def review_range(data):
    start, end = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    require(start <= end, "from must not be after to")
    return start, end


def read_all(source):
    """Yield (origin, records) for records and for paths of saved responses."""
    items = [source] if isinstance(source, str) else source
    inline = [item for item in items if isinstance(item, dict)]
    if inline:
        yield "input", inline
    for item in items:
        if isinstance(item, dict):
            continue
        found = read_json(item) if isinstance(item, str) else item
        if not isinstance(found, list):
            found = [found] if found else []
        yield (item if isinstance(item, str) else "input"), found


def read_entries(source, scope, start, end):
    """The user's entries that touch the review: {ID: record}."""
    first, last = day_bounds(start, berlin_zone())[0], day_bounds(end, berlin_zone())[1]
    entries = {}
    for origin, batch in read_all(source):
        require(len(batch) < RESPONSE_LIMIT, f"{origin} may be cut off at {len(batch)} entries. Read shorter periods")
        for entry in batch:
            key = entry["id"]
            require(type(key) is int and key > 0, "invalid entry ID")
            if entry["workspace_id"] != scope["workspace"] or entry.get("server_deleted_at"):
                continue
            require(entry["user_id"] == scope["user"], f"entry {key} belongs to another user")
            begin, stop = span(entry)
            if begin < last and (stop > first or begin >= first):
                entry = {name: value for name, value in entry.items() if name not in PROFILE}
                require(entries.setdefault(key, entry) == entry, f"entry {key} differs between reads. Read again")
    return entries


# Commands

def window(data, first, today):
    """The requested or default range with its UTC bounds and the matching Toggl query."""
    given = {key: date.fromisoformat(data[key]) for key in ("from", "to") if key in data}
    end = given.get("to") or (given.get("from") if first else None) or today - timedelta(days=1)
    start = given.get("from") or (end if first else end - timedelta(days=6))
    require(start <= end, "from must not be after to")
    require(not first or start == end, "the first review covers one day. Ask which one")
    lower, upper = day_bounds(start, berlin_zone())[0], day_bounds(end, berlin_zone())[1]
    oldest = day_bounds(today, berlin_zone())[0] - HISTORY
    require(lower >= oldest, "Toggl lists entries for the last three months only")
    return {"from": start.isoformat(), "to": end.isoformat(), "utc": [iso(lower), iso(upper)],
            "toggl_query": {"start_date": iso(max(lower - LOOKBACK, oldest)), "end_date": iso(upper), "meta": True}}


def status(folder, data, reviews):
    first = not any(record["first_run"] for _, record in reviews)
    return {"first_run": first, **window(data, first, datetime.now(berlin_zone()).date()), "directory": str(folder),
            "settings": next((record["settings"] for _, record in reviews if record.get("settings")), {}),
            "reviews": [{"review": name, **{key: record[key] for key in ("from", "to", "saved_at")}}
                        for name, record in reviews[:5]]}


def save(folder, data, first):
    start, end = review_range(data)
    require(not first or start == end, "the first review covers one day")
    require(data["org"].strip() and data["notes"].strip(), "missing organization or notes")
    entries = read_entries(data["entries"], data, start, end)
    rows = complete(data["rows"], entries, data, start, end)
    record = {key: data[key] for key in ("workspace", "user", "org", "from", "to", "notes")}
    record.update(format=FORMAT, first_run=first, saved_at=datetime.now(timezone.utc).isoformat(), rows=rows,
                  entries=list(entries.values()), settings=data.get("settings", {}),
                  preview=render(data, entries, rows, first))
    raw = encode(record)
    review = ("first-" if first else "review-") + hashlib.sha256(raw).hexdigest()[:12]
    store(folder / (review + ".json"), raw)
    return show(review, record)


def show(review, record):
    return f"## Proposal {review}\n\n{record['preview']}"


def check_approval(approval, record):
    require(isinstance(approval, dict) and approval.keys() <= {"all", "days", "rows", "deletes"}
            and type(approval.get("all", False)) is bool, "invalid approval fields")
    days, rows, deletes = (approval.get(key, []) for key in ("days", "rows", "deletes"))
    require(all(isinstance(value, list) for value in (days, rows, deletes)), "approval selectors must be arrays")
    actions = {row["id"]: row["action"] for row in record["rows"]}
    require(all(actions.get(key) == "delete" for key in deletes), "delete approval must name delete rows")
    require(all(key in actions for key in rows), "unknown approval target")
    known = {day.isoformat() for day in days_in(*review_range(record))}
    require(all(day in known for day in days), "approved day outside the review")


def refusal(row, days, approval):
    """Why this change must not be applied, or None."""
    if row["action"] == "delete":
        if row["id"] not in approval.get("deletes", []):
            return "a deletion needs its own approval by row"
    elif not (approval.get("all") or row["id"] in approval.get("rows", [])):
        open_days = days - set(approval.get("days", []))
        if open_days:
            return "not approved" if open_days == days else f"also changes {', '.join(sorted(open_days))}, not approved"


def protections(items):
    require(isinstance(items, list), "protected must be a list of IDs and dates")
    return {item if type(item) is int else date.fromisoformat(item).isoformat() for item in items}


def step(row):
    return {"row": row["id"], **{key: row[key] for key in ("action", "entry_id", "payload") if key in row}}


def select_changes(record, original, fresh, approval, protected):
    """Derive eligible rows and their safe order from the review and pre-write snapshot."""
    require(not record["first_run"], "first review is permanently read-only")
    require(record.get("format") == FORMAT, "this review was saved by an older helper. Propose it again")
    check_approval(approval, record)
    changes = [row for row in record["rows"] if row["action"] != "keep" or "overlap" in row]
    approved, skipped = [], {}
    for row in changes:
        target, days = row.get("entry_id"), {day.isoformat() for day in row_days(row, original)}
        reason = refusal(row, days, approval)
        if not reason:
            if row["action"] != "keep":
                approved.append(row["id"])
            if target in protected or days & protected:
                reason = "protected"
        if not reason and target and fresh.get(target) != original[target]:
            reason = f"entry {target} changed or disappeared since the review"
        if reason:
            skipped[row["id"]] = reason
    while True:
        # Dropping one row can block another one, so repeat until the rest fits together.
        active = [row for row in changes if row["id"] not in skipped]
        blocked = obstacles(active, fresh)
        if not blocked:
            order, blocked = write_order(active, fresh)
        for (field, name), members in grouped(changes).items():
            out = [row["id"] for row in members if row["id"] in skipped or row["id"] in blocked]
            for row in members if out else ():
                if row["id"] not in skipped:
                    blocked.setdefault(row["id"], f"{field} {name} needs {', '.join(out)} as well")
        if not blocked:
            break
        skipped.update(blocked)
    selection = {"approved": approved, "skipped": {key: skipped[key] for key in approved if key in skipped},
                 "order": [row["id"] for row in order]}
    return order, skipped, selection


def prepare(folder, data, record):
    start, end = review_range(record)
    original = {entry["id"]: entry for entry in record["entries"]}
    fresh = read_entries(data["entries"], record, start, end)
    protected = data.get("protected", [])
    order, skipped, selection = select_changes(record, original, fresh, data["approval"], protections(protected))
    before, after = daily(fresh, start, end), daily(overlay(fresh, order), start, end)
    reviewed, proposed = daily(original, start, end), daily(overlay(original, record["rows"]), start, end)

    def change(new, old, day):
        return new[day]["covered_seconds"] - old[day]["covered_seconds"]
    backup = None
    if order:
        now = datetime.now(timezone.utc)
        backup = folder / now.strftime("toggl-backup-%Y%m%dT%H%M%S%fZ.json")
        scope = {key: record[key] for key in ("workspace", "user", "from", "to")}
        store(backup, encode({**scope, "review": data["review"], "captured_at": now.isoformat(),
                              "entries": list(fresh.values()), "approval": data["approval"],
                              "protected": protected, **selection}))
    steps = [step(row) for row in order]
    return {"steps": steps, "skipped": skipped, "backup": backup and str(backup),
            "logged_seconds": {day: [before[day]["logged_seconds"], after[day]["logged_seconds"]] for day in before},
            "loses_time": [day for day in before
                           if change(after, before, day) < min(0, change(proposed, reviewed, day))],
            "drift": {"new": sorted(fresh.keys() - original.keys()), "missing": sorted(original.keys() - fresh.keys()),
                      "changed": sorted(key for key in fresh.keys() & original.keys() if fresh[key] != original[key])}}


def read_attempt(data, record):
    """Bind confirmations to this preparation. A backup never grants permission."""
    backup = read_json(data["backup"])
    require(not record["first_run"] and backup["review"] == data["review"] and
            all(backup[key] == record[key] for key in ("workspace", "user", "from", "to")),
            "the backup belongs to another review")
    require("approval" in backup, "backup lacks approval data. Reconcile this older attempt manually")
    original = {entry["id"]: entry for entry in record["entries"]}
    rows = {row["id"]: row for row in record["rows"] if row["action"] != "keep"}
    before = {entry["id"]: entry for entry in backup["entries"]}
    _, _, selection = select_changes(record, original, before, backup["approval"], protections(backup["protected"]))
    require(all(backup[key] == value for key, value in selection.items()), "inconsistent backup selection or order")
    require(isinstance(data["done"], dict) and data["done"].keys() <= set(backup["order"]),
            "done contains a row that was not prepared")
    assigned = set(before) | set(original)
    for key, target in data["done"].items():
        row = rows[key]
        require(type(target) is int and target > 0 and
                (target == row["entry_id"] if "entry_id" in row else target not in assigned),
                f"done names the wrong entry for {key}")
        assigned.add(target)
    actual = read_entries(data["entries"], record, *review_range(record))
    return backup, rows, before, actual


def expected(entries, rows, done):
    """Unconfirmed creates retain their proposal IDs for expected totals."""
    wanted = overlay(entries, rows)
    for key, target in done.items():
        if key in wanted:
            wanted[target] = {**wanted.pop(key), "id": target}
    return wanted


def differences(want, have):
    """Map each mismatched field to its expected value for recheck and verification."""
    changed = {field: want.get(field) for field in (*CONTENT, "start", "stop")
               if normal(field, want) != normal(field, have)}
    if want["stop"] is not None and ("duration" in want or "duration" in have):
        # A saved duration can itself be stale. The approved interval is authoritative.
        start, stop = span(want)
        seconds = (stop - start).total_seconds()
        if type(have.get("duration")) is not int or have["duration"] != seconds:
            changed["duration"] = seconds
    return changed


def recheck(data, record):
    """Allow only the next planned step, accounting for prior writes in this run."""
    backup, rows, before, actual = read_attempt(data, record)
    done, order = data["done"], backup["order"]
    require(set(done) == set(order[:len(done)]), "confirmed rows do not follow the prepared order")
    if len(done) == len(order):
        return {"step": None}
    row = rows[order[len(done)]]
    group = group_of(row)
    members = grouped(record["rows"])[group] if group else [row]
    protected = protections(data["protected"])
    affected = []
    for member in members:
        days = {day.isoformat() for day in row_days(member, before)}
        require(member.get("entry_id") not in protected and not days & protected, "group or target is protected")
        affected.extend(row_spans(member, before))
    wanted = expected(before, [rows[key] for key in done], done)
    written = set(done.values())
    for key in wanted.keys() | actual.keys():
        old, fresh = wanted.get(key), actual.get(key)
        if key in written or any(shared(span(entry), interval) for entry in (old, fresh) if entry
                                 for interval in affected) or any(m.get("entry_id") == key for m in members):
            require(old and fresh and (not differences(old, fresh) if key in written else old == fresh),
                    f"entry {key} changed before the write. Stop and verify")
    return {"step": step(row)}


def verify(data, record):
    """Compare with the approved result independently of what the client confirmed."""
    start, end = review_range(record)
    backup, rows, before, actual = read_attempt(data, record)
    approved = [rows[key] for key in backup["approved"]]
    # A skipped target may have drifted or vanished. Its approved values came from Phase 1.
    targets = {row.get("entry_id") for row in approved}
    before.update({entry["id"]: entry for entry in record["entries"] if entry["id"] in targets})
    wanted = expected(before, approved, data["done"])
    not_done = [key for key in backup["order"] if key not in data["done"]]
    failed, unknown = data.get("failed", []), data.get("uncertain", [])
    require(isinstance(failed, list) and isinstance(unknown, list) and
            set(failed + unknown) <= set(not_done) and not set(failed).intersection(unknown),
            "failed and uncertain must name distinct unconfirmed steps")
    uncertain = {span(rows[key]["payload"]): key for key in not_done if rows[key]["action"] == "create"}
    problems = []
    for key in sorted({key for key in wanted if type(key) is int} | actual.keys()):
        want, have = wanted.get(key), actual.get(key)
        if have is None:
            problems.append({"entry": key, "problem": "missing"})
        elif want is None:
            problems.append({"entry": key, "problem": "unexpected", "looks_like": uncertain.get(span(have))})
        else:
            problems += [{"entry": key, "problem": field, "expected": value, "actual": have.get(field)}
                         for field, value in differences(want, have).items()]
    totals, seen = daily(wanted, start, end), daily(actual, start, end)
    return {"ok": not (problems or not_done or backup["skipped"]), "problems": problems, "not_done": not_done,
            "failed": failed, "uncertain": unknown, "skipped": backup["skipped"],
            "unapproved": [key for key in rows if key not in backup["approved"]],
            "logged_seconds": {day: {"expected": totals[day]["logged_seconds"],
                                     "actual": seen[day]["logged_seconds"]} for day in totals}}


def run(command, data):
    if command == "ids":
        return {"ids": [ticket_ids(data["source"], text) for text in data["texts"]]}
    require(all(type(data[key]) is int and data[key] > 0 for key in ("workspace", "user")),
            "workspace and user must be positive integer IDs")
    if command == "match":
        start, end = review_range(data)
        events = [event for _, batch in read_all(data["events"]) for event in batch]
        return match(days_in(start, end), read_entries(data["entries"], data, start, end), events, data["hours"])
    folder = Path.home() / ".reconcile-toggl" / f"{data['workspace']}-{data['user']}"
    if command in ("status", "save"):
        reviews = saved_reviews(folder, data)
        if command == "status":
            return status(folder, data, reviews)
        return save(folder, data, not any(record["first_run"] for _, record in reviews))
    record = load(folder, data["review"], data)
    if command == "load":
        return show(data["review"], record)
    if command == "prepare":
        return prepare(folder, data, record)
    return recheck(data, record) if command == "recheck" else verify(data, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("ids", "status", "match", "save", "load", "prepare", "recheck", "verify"))
    parser.add_argument("file", nargs="?", help="JSON input, default stdin")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(args.command, read_json(args.file))
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, OSError) as error:
        detail = f"missing {error}" if isinstance(error, KeyError) else error
        print(f"Review blocked ({detail}). Check the input against --help.", file=sys.stderr)
        return 2
    print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
