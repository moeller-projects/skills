#!/usr/bin/env python3
"""Check one Berlin day from JSON. No files or services are changed."""

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def berlin_zone():
    name = "Europe/Berlin"
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        # Windows Python often lacks IANA data. Git for Windows bundles TZif.
        git = shutil.which("git.exe") if sys.platform == "win32" else None
        if git:
            root = Path(git).resolve().parent.parent
            for prefix in ("ucrt64", "mingw64", "usr"):
                path = root / prefix / "share" / "zoneinfo" / name
                if path.is_file():
                    with path.open("rb") as stream:
                        return ZoneInfo.from_file(stream, name)
        raise ValueError("Europe/Berlin is missing. Ask the user to install the tzdata package, "
                         "on Windows with: py -3 -m pip install tzdata") from None


def read_json(path=None):
    """Read bytes, not text. Windows would decode piped UTF-8 with a legacy code page."""
    return json.loads(Path(path).expanduser().read_bytes() if path else sys.stdin.buffer.read())


def work_time(day, value, zone):
    if value == "24:00":
        return datetime.combine(day + timedelta(days=1), datetime.min.time(), zone).astimezone(timezone.utc)
    if not isinstance(value, str) or not re.fullmatch(r"\d\d:\d\d(?:[+-]\d\d:\d\d)?", value):
        raise ValueError("expected HH:MM for working hours")
    wall = datetime.fromisoformat(f"{day}T{value}")
    local = wall.replace(tzinfo=None)
    # Round-trip both folds. A skipped wall time has no match, a repeated one has two.
    candidates = set()
    for fold in (0, 1):
        utc = local.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        actual = utc.astimezone(zone)
        if actual.replace(tzinfo=None) == local and wall.utcoffset() in (None, actual.utcoffset()):
            candidates.add(utc)
    if len(candidates) != 1:
        raise ValueError(f"{day} {value} needs a valid, unambiguous Berlin time and offset")
    return candidates.pop()


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("expected an ISO timestamp")
    # Azure sends up to seven fraction digits. Python 3.9 accepts only three or six.
    value = re.sub(r"\.(\d+)", lambda match: "." + match[1][:6].ljust(6, "0"), value)
    parsed = datetime.fromisoformat(re.sub(r"Z$", "+00:00", value))
    if parsed.utcoffset() is None:
        raise ValueError("timestamps need explicit offsets")
    return parsed


def day_bounds(day, zone):
    """UTC start and end of a Berlin day, which has 23 or 25 hours at a clock change."""
    return work_time(day, "00:00", zone), work_time(day, "24:00", zone)


def gaps_within(hours, merged, day, zone, first, last):
    gaps = []
    previous_end = first
    for pair in hours:
        start, stop = (work_time(day, value, zone) for value in pair)
        if not previous_end <= start < stop <= last:
            raise ValueError("expected ordered, non-overlapping work intervals within the day")
        previous_end = stop
        cursor = start
        for left, right in merged:
            if left >= stop:
                break
            if cursor < left:
                gaps.append([cursor, left])
            cursor = max(cursor, right)
        if cursor < stop:
            gaps.append([cursor, stop])
    return [[t.astimezone(zone).isoformat() for t in gap] for gap in gaps]


def check_day(day, hours, entries):
    if not isinstance(day, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        raise ValueError("day must be a Berlin calendar date YYYY-MM-DD")
    if not isinstance(hours, list) or not isinstance(entries, list):
        raise ValueError("hours and entries must be arrays")
    day = date.fromisoformat(day)
    zone = berlin_zone()
    first, last = day_bounds(day, zone)
    seen = set()
    spans = []
    unfinished = []
    zero_length = []
    for row in entries:
        identity = row["id"]
        if type(identity) not in (str, int) or not str(identity).strip() or str(identity) in seen:
            raise ValueError("expected unique entry or proposal IDs")
        seen.add(str(identity))
        start = timestamp(row["start"]).astimezone(timezone.utc)
        if row["stop"] is None:
            if start < last:
                unfinished.append(identity)
            continue
        stop = timestamp(row["stop"]).astimezone(timezone.utc)
        if stop < start:
            raise ValueError(f"entry {identity} stops before it starts")
        if stop == start:
            if first <= start < last:
                zero_length.append(identity)
            continue
        if start < last and stop > first:
            spans.append((max(first, start), min(last, stop), identity))
    spans.sort(key=lambda span: span[0])

    overlaps = []
    active = []
    merged = []
    logged = timedelta()
    for start, stop, identity in spans:
        logged += stop - start
        active = [(end, other) for end, other in active if end > start]
        overlaps.extend([other, identity] for _, other in active)
        active.append((stop, identity))
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
        else:
            merged.append((start, stop))
    gaps = gaps_within(hours, merged, day, zone, first, last)
    return {
        "order": [identity for _, _, identity in spans],
        "logged_seconds": logged.total_seconds(),
        "covered_seconds": sum((end - start).total_seconds() for start, end in merged),
        "overlaps": overlaps,
        "unfinished": unfinished,
        "zero_length": zero_length,
        "gaps": None if unfinished else gaps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="""\
A standalone check. review.py runs the same check for every day it handles.
Use a Berlin date and ordered local work intervals ([] on days off, 24:00
for midnight). On a repeated hour specify the offset, e.g. 02:30+01:00.
Entries need unique IDs and ISO timestamps with offsets or Z. Use null for
an unresolved stop. Gaps are Berlin pairs or null when unfinished. Totals
count closed spans only. Zero-length IDs are flagged separately.
Example input for python3 scripts/check_day.py [FILE], default stdin:
{"day":"2026-03-30","hours":[["08:00","18:00"]],
 "entries":[{"id":42,"start":"2026-03-30T07:00:00Z","stop":"2026-03-30T08:00:00Z"}]}
""", formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", help="JSON input, default stdin")
    args = parser.parse_args()
    try:
        data = read_json(args.file)
        print(json.dumps(check_day(data["day"], data["hours"], data["entries"])))
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as error:
        print(f"Invalid schedule ({error}). See --help for the required input.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
