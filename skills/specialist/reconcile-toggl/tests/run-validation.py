"""Exercise the reconciliation CLIs with synthetic data and a disposable home."""

from datetime import date
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECKER = SCRIPTS / "check_day.py"
DAY, NEXT = "2026-03-30", "2026-03-31"
sys.path.insert(0, str(SCRIPTS))


def at(clock, day=DAY):
    """A Berlin summer time. 24:30 means half past midnight on the next day."""
    if clock.startswith("24"):
        day, clock = NEXT, "00" + clock[2:]
    return f"{day}T{clock}:00+02:00" if len(clock) == 5 else f"{day}T{clock}+02:00"


def entry(identity, start, stop):
    return {"id": identity, "start": start, "stop": stop}


def run_check(entries, day=DAY, hours=()):
    return subprocess.run(
        [sys.executable, str(CHECKER)],
        input=json.dumps({"day": day, "hours": hours, "entries": entries}),
        text=True, capture_output=True, check=False,
    )


class DayChecks(unittest.TestCase):
    def schedule(self, entries, **kwargs):
        result = run_check(entries, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_partial_split_collides_but_full_split_preserves_time(self):
        start, middle, end = at("09:00"), at("10:00"), at("11:00")
        original = entry(42, start, end)
        second = entry("new", middle, end)
        partial = self.schedule([second, original])
        self.assertEqual(partial.get("overlaps"), [[42, "new"]])
        self.assertEqual(partial["logged_seconds"], 10800)
        self.assertEqual(partial["covered_seconds"], 7200)
        full = self.schedule([second, entry(42, start, middle)])
        self.assertEqual(full["overlaps"], [])
        self.assertEqual(full["order"], [42, "new"])
        self.assertEqual(full["logged_seconds"], 7200)
        self.assertEqual(full["covered_seconds"], 7200)

    def test_clip_by_local_midnight_and_measure_real_elapsed_time(self):
        for day, expected in [("2026-03-29", 23), ("2026-10-25", 25)]:
            with self.subTest(day=day):
                entire = entry(1, "2026-03-28T20:00:00Z", "2026-10-26T22:00:00Z")
                result = self.schedule([entire], day=day, hours=[["00:00", "24:00"]])
                self.assertEqual(result.get("logged_seconds"), expected * 3600)
                self.assertEqual(result["order"], [1])
                self.assertEqual(result["gaps"], [])

    def test_winter_hours_come_from_berlin(self):
        work = entry(42, "2026-01-19T07:00:00Z", "2026-01-19T16:00:00Z")
        outside = entry(2, "2026-01-19T23:00:00Z", "2026-01-20T00:00:00Z")
        result = self.schedule([work, outside], day="2026-01-19", hours=[["08:00", "18:00"]])
        self.assertEqual(result["order"], [42])
        self.assertEqual(result["gaps"], [["2026-01-19T17:00:00+01:00", "2026-01-19T18:00:00+01:00"]])

    def test_clock_change_requires_real_unambiguous_work_times(self):
        for day in ("2026-03-29", "2026-10-25"):
            result = run_check([], day=day, hours=[["02:30", "04:00"]])
            self.assertEqual(result.returncode, 2)
            self.assertIn("02:30", result.stderr)
        hours = [["02:30+02:00", "02:30+01:00"]]
        result = self.schedule([], day="2026-10-25", hours=hours)
        self.assertEqual(result["gaps"], [["2026-10-25T02:30:00+02:00", "2026-10-25T02:30:00+01:00"]])

    def test_zero_seconds_are_flagged_and_reversed_times_name_the_entry(self):
        start, stop = "2026-03-30T07:00:00Z", "2026-03-30T08:00:00Z"
        result = self.schedule([entry(42, start, stop), entry(177, start, start)])
        self.assertEqual(result["zero_length"], [177])
        self.assertEqual(result["logged_seconds"], 3600)
        self.assertEqual(result["overlaps"], [])
        error = run_check([entry(178, stop, start)])
        self.assertEqual(error.returncode, 2)
        self.assertIn("178", error.stderr)

    def test_nested_overlaps_and_gaps_exclude_breaks(self):
        a, b, c, d, e, f, g = [at(f"{hour:02}:00") for hour in range(8, 15)]
        result = self.schedule(
            [entry(1, b, e), entry(2, c, d), entry(3, c, e)],
            hours=[["08:00", "12:00"], ["13:00", "14:00"]],
        )
        self.assertEqual(result.get("gaps"), [[a, b], [f, g]])
        self.assertEqual(result["overlaps"], [[1, 2], [1, 3], [2, 3]])
        self.assertEqual(result["covered_seconds"], 10800)
        self.assertEqual(result["logged_seconds"], 21600)

    def test_no_invented_end_for_unfinished_entry(self):
        result = self.schedule([entry(1, at("00:00"), None)], hours=[["08:00", "18:00"]])
        self.assertEqual(result["unfinished"], [1])
        self.assertEqual(result["logged_seconds"], 0)
        self.assertIsNone(result["gaps"])

    def test_short_and_seven_digit_fractions_parse_on_every_python(self):
        result = self.schedule([entry(1, "2026-03-30T07:00:00.5Z", "2026-03-30T07:00:01.1234567+00:00")])
        self.assertAlmostEqual(result["logged_seconds"], 0.623456)

    def test_bad_inputs_never_yield_a_schedule(self):
        start, stop = at("00:00"), at("00:00", NEXT)
        valid = entry(1, start, stop)
        for case in [
            {"entries": [entry(1, start[:-6], stop)]},
            {"entries": [entry(1, stop, start)]},
            {"entries": [valid, valid]},
            {"entries": [entry(None, start, stop)]},
            {"entries": [entry(1, "bad", None)]},
            {"entries": [], "day": ["2026-01-19T00:00:00+02:00", "2026-01-20T00:00:00+02:00"]},
            {"entries": [], "day": "2026-01-19", "hours": [["08:00+02:00", "18:00"]]},
            {"entries": [], "hours": [["08:00", "25:00"]]},
            {"entries": [], "hours": [["08:00", "12:00"], ["11:00", "17:00"]]},
        ]:
            with self.subTest(case=case):
                result = run_check(**case)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertIn("Invalid schedule", result.stderr)


class HelperCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.scope = {"workspace": 10, "user": 11}
        self.entries = [self.record(1, "09:00", "10:00"), self.record(2, "10:00", "11:00")]

    def record(self, identity, begin, end, **fields):
        return {**entry(identity, at(begin), end and at(end)), "user_id": 11, "workspace_id": 10, "at": "v1",
                "description": f"#{100 + identity} Subject", "project_id": 7, "project_name": "Shop", "task_id": 30,
                "billable": True, "tag_ids": [5], **fields}

    def call(self, command, data, environment=None):
        return subprocess.run([sys.executable, str(SCRIPTS / "review.py"), command], input=data, capture_output=True,
                              env={**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                                   **(environment or {})}, check=False)

    def review(self, command, fail=None, **data):
        result = self.call(command, json.dumps({**self.scope, **data}).encode())
        if fail:
            self.assertEqual(result.returncode, 2, result)
            self.assertIn(fail, result.stderr.decode())
            self.assertFalse(result.stdout)
            return None
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        output = result.stdout.decode()
        return json.loads(output) if output.startswith("{") else output

    def change(self, action, target=None, **fields):
        row = {"action": action, "confidence": "high", "reason": "commit 1a2b3c"}
        if target:
            row["entry_id"] = target
        groups = {key: fields.pop(key) for key in ("split", "overlap", "group") if key in fields}
        for key in ("start", "stop"):
            if key in fields:
                fields[key] = at(fields[key])
        return {**row, **groups, **({"payload": fields} if fields else {})}

    def new(self, start, stop, **fields):
        return self.change("create", start=start, stop=stop,
                           **{"description": "#200 New", "project_id": 7, "billable": True, **fields})

    def plan(self, *rows, **fields):
        return {"org": "contoso", "from": DAY, "to": DAY, "entries": self.entries, "notes": "Scope and questions.",
                "rows": list(rows), **fields}

    def save(self, *rows, **fields):
        """Save a later review and return its ID and preview."""
        if self.review("status")["first_run"]:
            self.review("save", **self.plan(entries=[]))
        text = self.review("save", **self.plan(*rows, **fields))
        return text.split()[2], text

    def stored(self, review):
        return json.loads(next(self.home.rglob(review + ".json")).read_text(encoding="utf-8"))

    def refuse(self, message, *rows, **fields):
        self.review("save", fail=message, **self.plan(*rows, **fields))

    def prepare(self, review, approval, entries=None, **fields):
        return self.review("prepare", review=review, approval=approval,
                           entries=self.entries if entries is None else entries, **fields)


class MatchChecks(HelperCase):
    def test_only_positive_time_counts_as_logged_for_a_ticket(self):
        self.entries = [self.record(1, "08:00", "08:00"), self.record(2, "09:00", None),
                        self.record(3, "08:30", "08:30"), self.record(4, "08:40", "08:50")]
        events = [{"ticket": ticket, "at": at("08:45"), "source": "edit"} for ticket in ("#101", "#102")]
        day = self.match(events)["days"][0]
        self.assertCountEqual(day["activity_without_time"], ["#101", "#102"])
        self.assertEqual(day["time_without_activity"], ["#104"])
        self.assertEqual(day["unfinished"], [2])
        self.assertEqual(day["zero_length"], [1, 3])

    def ids(self, source, *texts):
        return self.review("ids", source=source, texts=list(texts))["ids"]

    def test_pull_requests_are_never_work_items(self):
        texts = ["PR #1234, Pull Request #45, AB#67, #89 and #89", "PRs #12 and #13", "PR #12, #13", "Merge (PR #12)",
                 "PR (#12)", "PR-#12", "PR no. #12", "Pull-Requests #12 und #13", "PR #12 for #34",
                 "Merged PR 99: Fix. Related work items: #34"]
        self.assertEqual(self.ids("toggl", *texts), [["#89"], [], [], [], [], [], [], [], ["#34"], ["#34"]])
        self.assertEqual(self.ids("commit", texts[0]), [["#67", "#89"]])

    def test_freshdesk_is_a_separate_namespace_with_or_without_a_space(self):
        texts = ["FD#4321, #8765, FD#4321 and PR #45", "FD #4321 Login", "Freshdesk ticket #4321",
                 "FD#12345 and #4321; bare 13579 and 4321 are untyped", "xFD#4321 FD#0437 FD#4321x FD#0"]
        expected = [["FD#4321", "#8765"], ["FD#4321"], ["FD#4321"], ["FD#12345", "#4321"], []]
        self.assertEqual(self.ids("toggl", *texts), expected)
        self.assertEqual(self.ids("commit", *texts), expected)
        self.review("ids", fail="source", source="other", texts=["#1"])

    def match(self, events=(), hours=None, **fields):
        return self.review("match", **{"from": DAY, "to": DAY, "entries": self.entries, "events": list(events),
                                       "hours": hours or {}, **fields})

    def test_join_uses_berlin_days_and_typed_tickets(self):
        self.entries[1]["description"] = "FD#101 Other system"
        self.entries += [self.record(3, "12:00", "13:00", description="Daily"),
                         self.record(4, "14:00", "15:00", description="#300 FD#301 Both")]
        events = [
            {"at": "2026-03-30T07:12:33.1234567Z", "ticket": "#101", "source": "commit 1"},
            {"at": "2026-03-29T22:30:00Z", "ticket": "#102", "source": "comment on #102"},
            {"at": "2026-03-30T08:00:00Z", "ticket": "#300", "source": "PR 5"},
            {"at": "2026-03-30T08:00:00Z", "ticket": None, "source": "commit 2, links disagree"},
            {"at": "2026-03-30T22:00:00Z", "ticket": "#101", "source": "next day"},
        ]
        result = self.match(events, {"mon": [["08:00", "12:00"]]})
        day = result["days"][0]
        self.assertEqual(day["tickets"]["#101"], {"seconds": 3600, "entries": [1], "events": 1})
        self.assertEqual(day["activity_without_time"], ["#102"])
        self.assertEqual(day["time_without_activity"], [])
        self.assertEqual(day["no_ticket"], [3])
        self.assertEqual(day["several_tickets"], {"4": ["#300", "FD#301"]})
        self.assertEqual(day["unassigned_activity"], ["commit 2, links disagree"])
        self.assertEqual(day["gaps"], [[at("08:00"), at("09:00")], [at("11:00"), at("12:00")]])
        self.assertEqual(result["events_outside_range"], 1)

    def test_dates_override_weekdays_and_long_entries_are_flagged(self):
        hours = {"mon": [["09:00", "11:00"]], "tue": [["09:00", "11:00"]], NEXT: []}
        self.entries = [self.record(1, "09:00", "12:00")]
        monday, tuesday = self.match(hours=hours, to=NEXT)["days"]
        self.assertEqual(monday["longer_than_a_working_day"], [1])
        self.assertEqual(tuesday["gaps"], [])
        self.review("match", fail="holiday", **{"from": DAY, "to": DAY}, entries=[], events=[], hours={"holiday": []})
        self.review("match", fail="FD#34", **{"from": DAY, "to": DAY}, entries=[], hours={},
                    events=[{"at": at("09:00"), "ticket": "12", "source": "x"}])

    def test_long_entry_threshold_uses_elapsed_berlin_work_intervals(self):
        autumn, spring = "2026-10-25", "2026-03-29"
        for day, hours, length in [
            (autumn, {autumn: [["02:30+02:00", "02:30+01:00"]]}, 1),
            (autumn, {"sun": [["01:00", "04:00"]]}, 4),
            (spring, {"sun": [["01:00", "04:00"]]}, 2),
            (spring, {"sun": [["08:00", "18:00"]], spring: [["01:00", "04:00"], ["23:00", "24:00"]]}, 3),
        ]:
            with self.subTest(day=day, hours=hours):
                entries = [dict(item, start=f"{day}T08:00:00Z", stop=f"{day}T{8 + length:02}:00:0{i}Z")
                           for i, item in enumerate(self.entries)]
                result = self.match(hours=hours, entries=entries, **{"from": day, "to": day})
                self.assertEqual(result["days"][0]["longer_than_a_working_day"], [2])

    def test_long_entry_threshold_still_uses_the_longest_configured_weekday(self):
        entries = [self.record(1, "08:00", "12:00"), self.record(2, "12:00", "16:01")]
        for hours in ({"tue": [["08:00", "12:00"]]},
                      {"mon": [["08:00", "09:00"]], "tue": [["20:00+02:00", "24:00"]]},
                      {"sun": [["01:00+02:00", "04:00+01:00"]]}):
            with self.subTest(hours=hours):
                day = self.match(hours=hours, entries=entries)["days"][0]
                self.assertEqual(day["longer_than_a_working_day"], [2])

    def test_saved_responses_are_merged_and_filtered(self):
        first, second, current = (self.home / name for name in ("one.json", "two.json", "current.json"))
        old = self.record(8, "09:00", "10:00", start=at("09:00", "2026-03-01"), stop=at("10:00", "2026-03-01"))
        carried = self.record(9, "09:00", "00:30", start=at("23:30", "2026-03-29"))
        first.write_text(json.dumps([*self.entries, old, carried]), encoding="utf-8")
        foreign = self.record(7, "09:00", "10:00", workspace_id=99, user_id=11)
        deleted = self.record(6, "09:00", "10:00", server_deleted_at="2026-03-30T10:00:00Z")
        second.write_text(json.dumps([self.entries[0], foreign, deleted]), encoding="utf-8")
        current.write_text("null", encoding="utf-8")
        paths = [str(first), str(second), str(current)]
        day = self.match(entries=paths)["days"][0]
        self.assertEqual(day["logged_seconds"], 9000)
        self.assertEqual({key for item in day["tickets"].values() for key in item["entries"]}, {1, 2, 9})
        second.write_text(json.dumps([{**self.entries[0], "description": "edited"}]), encoding="utf-8")
        arguments = {"from": DAY, "to": DAY, "events": [], "hours": {}}
        self.review("match", fail="differs between reads", entries=paths, **arguments)
        first.write_text(json.dumps([self.record(i, "09:00", "10:00") for i in range(1, 1001)]), encoding="utf-8")
        self.review("match", fail="cut off", entries=str(first), **arguments)
        self.review("match", fail="another user", entries=[self.record(1, "09:00", "10:00", user_id=12)], **arguments)

    def test_limit_applies_per_response_for_inline_and_saved_pages(self):
        page = self.home / "page.json"
        # Repeated records still count toward the page limit before deduplication.
        for size in (999, 1000, 1001):
            records = [self.entries[0]] * size
            page.write_text(json.dumps(records), encoding="utf-8")
            for source in (records, str(page)):
                with self.subTest(size=size, inline=isinstance(source, list)):
                    if size < 1000:
                        self.assertEqual(self.match(entries=source)["days"][0]["logged_seconds"], 3600)
                    else:
                        self.review("match", fail="cut off", entries=source, events=[], hours={},
                                    **{"from": DAY, "to": DAY})
        pages = [records[:600], records[600:]]
        self.assertEqual(self.match(entries=pages)["days"][0]["logged_seconds"], 3600)


class ProposalChecks(HelperCase):
    def test_preview_uses_elapsed_time_across_both_clock_changes(self):
        from check_day import berlin_zone
        from preview import clock
        # Match a cached ZoneInfo even on systems that load Berlin from a file.
        with patch("preview.berlin_zone", return_value=berlin_zone()):
            for day, expected in [("2026-03-29", "01:30 +01:00–03:30 +02:00"),
                                  ("2026-10-25", "02:30 +02:00–02:30 +01:00")]:
                with self.subTest(day=day):
                    item = entry(1, day + "T00:30:00Z", day + "T01:30:00Z")
                    self.assertEqual(clock(item, date.fromisoformat(day)), expected + ", 1:00 h")

    def test_unchanged_days_still_show_their_entries(self):
        text = self.review("save", **self.plan())
        self.assertIn("| Row | Current entry |", text)
        self.assertEqual(text.count("| unchanged | keep | No change proposed | low |"), 2)
        self.assertLess(text.index("ID 1;"), text.index("ID 2;"))
        overnight = self.record(3, "23:00", "24:30")
        _, text = self.save(self.change("update", 1, description="#101 Fix"), to=NEXT,
                            entries=[*self.entries, overnight])
        self.assertEqual(text.count("ID 3;"), 2)
        self.assertEqual(text.count("| Row | Current entry |"), 2)

    def test_preview_comes_from_the_stored_requests(self):
        self.entries[1]["description"] = "Prüfung | Müller\nneu"
        review, text = self.save(self.change("update", 1, description="#5 Neu", billable=False))
        self.assertIn('| R1 | ID 1; 09:00–10:00 +02:00, 1:00 h; "#101 Subject"; billable | "#5 Neu"; not billable '
                      "| update | commit 1a2b3c | high |", text)
        self.assertIn('ID 2; 10:00–11:00 +02:00, 1:00 h; "Prüfung \\| Müller neu" | unchanged', text)
        self.assertIn("Logged 2:00 h (unchanged), unique time 2:00 h (unchanged).", text)
        row = self.stored(review)["rows"][0]
        self.assertEqual(row["payload"], {"description": "#5 Neu", "billable": False, "workspace_id": 10})
        self.assertEqual(self.review("load", review=review), text)

    def test_rows_are_numbered_by_time_and_other_days_are_mentioned(self):
        late = self.record(3, "23:30", "24:30")
        rows = [self.change("delete", 3), self.new("12:00", "13:00"), self.change("update", 1, description="#5 a"),
                {"action": "keep", "confidence": "low", "entry_id": 2, "reason": "Which ticket?"}]
        _, text = self.save(*rows, to=NEXT, entries=[*self.entries, late])
        order = [line.split("|")[4].strip() for line in text.splitlines() if line.startswith("| R")]
        self.assertEqual(order[1:], ["update", "keep", "create", "delete"])
        self.assertIn("Also changed by R4, listed under another day.", text)
        self.assertIn("23:30–2026-03-31 00:30 +02:00", text)

    def test_one_split_and_three_midpoint_repairs_remove_only_duplicate_time(self):
        times = [("08:00", "10:30"), ("10:30", "11:00:28"), ("11:00", "12:00:03"), ("12:00", "13:00"),
                 ("14:00", "15:01"), ("15:00", "16:00")]
        self.entries = [self.record(i, *pair) for i, pair in enumerate(times, 1)]
        rows = [self.change("update", 1, split="A", description="#1 a"),
                self.change("create", split="A", description="FD#2 b")]
        rows += [self.change("update", key, overlap=name) for name, chain in (("B", (2, 3, 4)), ("C", (5, 6)))
                 for key in chain]
        _, text = self.save(*rows)
        self.assertIn("Logged 7:01:31 h → 7:00 h (−0:01:31 h), unique time 7:00 h (unchanged).", text)
        for part in ("08:00–09:15", "09:15–10:30", "10:30–11:00:14", "11:00:14–12:00:01", "12:00:01–13:00",
                     "14:00–15:00:30", "15:00:30–16:00"):
            self.assertIn(f"{part} +02:00", text)

    def test_split_defaults_to_equal_portions_and_keeps_the_billing_fields(self):
        self.entries[0]["stop"] = at("09:01:41")
        rows = [self.change("update", 1, split="A", description="#1 a"),
                self.change("create", split="A", description="FD#2 b"),
                self.change("create", split="A", description="#3 c", project_id=None, billable=False)]
        review, _ = self.save(*rows)
        first, second, third = (row["payload"] for row in self.stored(review)["rows"])
        self.assertEqual([first["duration"], second["duration"], third["duration"]], [33, 33, 35])
        inherited = [second[field] for field in ("project_id", "task_id", "tag_ids", "billable")]
        self.assertEqual(inherited, [7, 30, [5], True])
        self.assertEqual((third["project_id"], third["task_id"], third["billable"]), (None, None, False))
        self.assertEqual((second["created_with"], second["workspace_id"]), ("reconcile-toggl", 10))
        self.assertEqual((second["start"], second["stop"]), ("2026-03-30T07:00:33Z", "2026-03-30T07:01:06Z"))

    def test_split_accepts_an_allocation_only_if_it_partitions_the_block(self):
        rows = [self.change("update", 1, split="A", stop="09:45"),
                self.change("create", split="A", start="09:45", description="#2 b")]
        review, _ = self.save(*rows)
        self.assertEqual([row["payload"]["duration"] for row in self.stored(review)["rows"]], [2700, 900])
        rows[1]["payload"]["start"] = at("09:50")
        self.refuse("without gaps or overlaps", *rows)
        rows[1]["payload"].update(start=at("09:45"), stop=at("09:55"))
        self.refuse("entire source", *rows)
        del rows[1]["payload"]["stop"]
        del rows[1]["payload"]["start"]
        self.refuse("every portion", *rows)
        self.refuse("one update and at least one create", rows[0])
        self.entries.append(self.record(3, "09:10", "09:20"))
        self.refuse("entry 3 also overlaps split A", self.change("update", 1, split="A", description="#1 a"),
                    self.change("create", split="A", description="#2 b"))

    def test_midpoint_repair_covers_only_two_crossing_entries(self):
        self.entries[1]["start"] = at("09:59:57")
        pair = [self.change("update", key, overlap="B") for key in (2, 1)]
        review, _ = self.save(*pair)
        rows = self.stored(review)["rows"]
        self.assertEqual((rows[0]["payload"]["stop"], rows[1]["payload"]["start"]), ("2026-03-30T07:59:58Z",) * 2)
        self.assertEqual((rows[0]["payload"]["duration"], rows[1]["payload"]["duration"]), (3598, 3602))
        wrong = [self.change("update", 1, overlap="B", stop="09:59:59"),
                 self.change("update", 2, overlap="B", start="09:59:59")]
        self.refuse("midpoint", *wrong)
        self.entries.append(self.record(3, "09:30", "09:40"))
        self.refuse("entry 3 also overlaps overlap B", *pair)
        self.entries.pop()
        self.entries[1]["stop"] = at("09:59:59")
        self.refuse("crossing", *pair)
        self.refuse("two or more updates", pair[0])
        self.entries[1].update(start=f"{DAY}T09:59:57.500+02:00", stop=at("11:00"))
        self.refuse("whole seconds", *pair)
        times = [("09:00", "10:00"), ("09:20", "10:20"), ("09:40", "10:40")]
        self.entries = [self.record(key, *pair) for key, pair in enumerate(times, 1)]
        self.refuse("three entries overlap at the same time",
                    *(self.change("update", key, overlap="B") for key in (1, 2, 3)))

    def test_new_overlaps_are_refused(self):
        self.refuse("rows[0]: would overlap entry 2", self.change("update", 1, stop="10:30"))
        self.refuse("rows[1]: would overlap rows[0]", self.new("12:00", "13:00"), self.new("12:30", "13:30"))
        self.entries[1]["stop"] = None
        self.refuse("would overlap entry 2", self.new("20:00", "21:00"))
        self.refuse("still running", self.change("update", 2, description="#5 a"))

    def test_time_changes_always_state_start_stop_and_duration(self):
        review, _ = self.save(self.change("update", 1, stop="09:30"), self.change("update", 2, start="10:30"))
        self.assertEqual([row["payload"] for row in self.stored(review)["rows"]], [
            {"start": "2026-03-30T07:00:00Z", "stop": "2026-03-30T07:30:00Z", "duration": 1800, "workspace_id": 10},
            {"start": "2026-03-30T08:30:00Z", "stop": "2026-03-30T09:00:00Z", "duration": 1800, "workspace_id": 10}])
        for duration in (3600, -1, 0, "1800"):
            with self.subTest(duration=duration):
                self.refuse("duration", self.change("update", 1, stop="09:30", duration=duration))
        self.refuse("positive duration", self.change("update", 1, stop="09:00"))
        self.refuse("stops before it starts", self.change("update", 1, stop="08:00"))

    def test_projects_and_tasks_stay_consistent_without_a_billing_rule(self):
        self.refuse("Clear task_id", self.change("update", 1, project_id=None))
        self.refuse("needs its own task_id", self.change("update", 1, project_id=8))
        self.refuse("Clear task_id", self.new("12:00", "13:00", project_id=None, task_id=30))
        review, text = self.save(self.change("update", 1, project_id=None, task_id=None))
        self.assertIn("project Shop (7); task 30 | project none; task none |", text)
        payload = self.stored(review)["rows"][0]["payload"]
        self.assertEqual(payload, {"project_id": None, "task_id": None, "workspace_id": 10})

    def test_a_new_entry_states_everything_that_could_default_silently(self):
        for field in ("description", "project_id", "billable", "start", "stop"):
            row = self.new("12:00", "13:00")
            del row["payload"][field]
            with self.subTest(field=field):
                self.refuse(field, row)

    def test_unsafe_or_unclear_rows_are_refused(self):
        update = self.change("update", 1, description="#5 a")
        for message, row in [
            ("low confidence", {**update, "confidence": "low"}),
            ("unknown confidence", {**update, "confidence": "sure"}),
            ("unknown row field splitt", {**update, "splitt": "A"}),
            ("reason", {**update, "reason": " "}),
            ("missing 'action'", {"confidence": "high"}),
            ("two groups", {**update, "split": "A", "overlap": "B"}),
            ("missing group ID", {**update, "overlap": ""}),
            ("not in the review range", self.change("update", 99, description="#5 a")),
            ("one ticket", self.change("update", 1, description="#5 FD#6 a")),
            ("changes nothing", self.change("update", 1, description=" #101 Subject")),
            ("tag_action", self.change("update", 1, tag_ids=[6])),
            ("billable", self.change("update", 1, billable="false")),
            ("numeric IDs", self.change("update", 1, project_id="8")),
            ("cannot target", {**self.new("12:00", "13:00"), "entry_id": 1}),
            ("unexpected payload", {**self.change("delete", 1), "payload": {"description": "x"}}),
            ("outside the review range", self.change("create", description="#5 a", project_id=7, billable=True,
                                                     start="23:30", stop="24:30")),
        ]:
            with self.subTest(message=message):
                self.refuse(message, row)
        self.refuse("one row per existing entry", update, self.change("delete", 1))
        self.assertTrue(self.review("status")["first_run"])

    def test_payload_cannot_leave_the_reviewed_scope(self):
        for field, value in (("start_date", NEXT), ("uid", 22), ("wid", 20), ("shared_with_user_ids", [22]),
                             ("tags", ["new"])):
            with self.subTest(field=field):
                self.refuse("unsupported", self.new("12:00", "13:00", **{field: value}))
        self.refuse("workspace scope", self.new("12:00", "13:00", workspace_id=20))
        self.refuse("user scope", self.new("12:00", "13:00", user_id=12))

    def test_tags_change_by_id_and_action(self):
        review, text = self.save(self.change("update", 1, tag_ids=[6], tag_action="add"))
        self.assertIn("tags 5 | tags 5, 6 |", text)
        payload = self.stored(review)["rows"][0]["payload"]
        self.assertEqual(payload, {"tag_ids": [6], "tag_action": "add", "workspace_id": 10})


class RecordChecks(HelperCase):
    def test_first_review_is_one_day_and_permanently_read_only(self):
        self.assertTrue(self.review("status")["first_run"])
        self.review("status", fail="one day", **{"from": DAY, "to": NEXT})
        self.refuse("one day", to=NEXT)
        row = self.change("update", 1, description="#5 a")
        text = self.review("save", **self.plan(row, settings={"hours": {"mon": []}}))
        self.assertIn("read-only and can never be applied", text)
        first = text.split()[2]
        state = self.review("status")
        self.assertFalse(state["first_run"])
        self.assertEqual(state["settings"], {"hours": {"mon": []}})
        self.assertEqual([item["review"] for item in state["reviews"]], [first])
        self.assertTrue(self.review("status", user=12)["first_run"])
        self.review("prepare", fail="first review", review=first, approval={"all": True}, entries=self.entries)
        self.assertFalse(list(self.home.rglob("toggl-backup-*.json")))

    def test_window_defaults_and_toggl_limits(self):
        from review import window
        today = date(2026, 4, 1)
        first = window({}, True, today)
        self.assertEqual((first["from"], first["to"]), (NEXT, NEXT))
        later = window({}, False, today)
        self.assertEqual((later["from"], later["to"]), ("2026-03-25", NEXT))
        self.assertEqual(later["utc"], ["2026-03-24T23:00:00Z", "2026-03-31T22:00:00Z"])
        self.assertEqual(later["toggl_query"]["start_date"], "2026-02-10T23:00:00Z")
        self.assertEqual(window({"from": DAY}, True, today)["to"], DAY)
        old = window({"from": "2026-01-10", "to": "2026-01-11"}, False, today)
        self.assertEqual(old["toggl_query"]["start_date"], "2026-01-02T22:00:00Z")
        with self.assertRaisesRegex(ValueError, "three months"):
            window({"from": "2025-12-01", "to": "2025-12-01"}, False, today)

    def test_records_of_the_previous_helper_still_count(self):
        folder = self.home / ".reconcile-toggl" / "10-11"
        folder.mkdir(parents=True)

        def old(first):
            raw = json.dumps({"workspace": 10, "user": 11, "org": "x", "from": DAY, "to": DAY, "entries": [],
                              "rows": [], "preview": "table", "first_run": first,
                              "saved_at": "2026-03-31T08:00:00+00:00"}).encode()
            name = ("first-" if first else "review-") + hashlib.sha256(raw).hexdigest()
            (folder / (name + ".json")).write_bytes(raw)
            return name
        old(True)
        self.assertFalse(self.review("status")["first_run"])
        self.review("prepare", fail="older helper", review=old(False), approval={"all": True}, entries=[])

    def test_changed_records_are_refused_and_named(self):
        review, _ = self.save(self.change("update", 1, description="#5 a"))
        next(self.home.rglob(review + ".json")).write_text("{}", encoding="utf-8")
        self.review("prepare", fail="changed after it was saved", review=review, approval={"all": True},
                    entries=self.entries)
        self.assertEqual(len(self.review("status")["reviews"]), 1)
        first = next(self.home.rglob("first-*.json"))
        first.write_bytes(first.read_bytes()[:40])
        self.review("status", fail=first.name)

    def test_records_are_private_and_free_of_credentials(self):
        self.entries[0]["meta"] = {"api_token": "fixture"}
        self.refuse("credential")
        self.assertFalse(list(self.home.rglob("*.json")))
        del self.entries[0]["meta"]
        self.entries[0]["user_name"] = "Alex Chen"
        review, _ = self.save()
        self.assertNotIn("user_name", self.stored(review)["entries"][0])
        self.assertFalse(list(self.home.rglob("*.tmp")))
        if os.name == "posix":
            folder = self.home / ".reconcile-toggl"
            modes = {path.stat().st_mode & 0o777 for path in (folder, folder / "10-11")}
            self.assertEqual((modes, (folder / "10-11" / f"{review}.json").stat().st_mode & 0o777), ({0o700}, 0o600))

    def test_utf8_survives_a_legacy_code_page(self):
        self.entries[0]["description"] = "Rückfrage “Müller”"
        data = json.dumps({**self.scope, **self.plan()}, ensure_ascii=False).encode("utf-8")
        result = self.call("save", data, {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        self.assertEqual(result.returncode, 0, result.stderr)
        review = result.stdout.decode("utf-8").split()[2]
        self.assertEqual(self.stored(review)["entries"][0]["description"], "Rückfrage “Müller”")


class Toggl:
    """An in-memory service that answers like the documented endpoints."""

    def __init__(self, entries):
        self.entries = {item["id"]: dict(item) for item in entries}
        self.next = 9000

    def send(self, step):
        if step["action"] == "delete":
            del self.entries[step["entry_id"]]
            return step["entry_id"]
        fields = {key: value for key, value in step["payload"].items() if key != "created_with"}
        if step["action"] == "create":
            self.next += 1
            self.entries[self.next] = {"id": self.next, "user_id": 11, "at": "new", **fields}
            return self.next
        self.entries[step["entry_id"]].update(fields, at="v2")
        return step["entry_id"]

    def read(self):
        return list(self.entries.values())


class ApplyChecks(HelperCase):
    def test_transfers_preserve_coverage_after_every_write(self):
        self.entries.append(self.record(3, "11:00", "12:00"))
        for group in ({"group": "C"}, {}):
            with self.subTest(group=group):
                review, _ = self.save(self.change("update", 1, stop="09:30", **group),
                                      self.change("update", 2, start="09:30", stop="10:30", **group),
                                      self.change("update", 3, start="10:30", **group))
                plan = self.prepare(review, {"all": True})
                self.assertEqual([step["row"] for step in plan["steps"]], ["R3", "R2", "R1"])
                service = Toggl(self.entries)
                for step in plan["steps"]:
                    service.send(step)
                    self.assertEqual(json.loads(run_check(service.read()).stdout)["covered_seconds"], 10800)

    def test_cyclic_transfer_skips_the_group_but_allows_independent_work(self):
        rows = [self.change("update", 1, group="C", start="10:00", stop="11:00"),
                self.change("update", 2, group="C", start="09:00", stop="10:00")]
        review, _ = self.save(*rows)
        plan = self.prepare(review, {"all": True})
        self.assertIsNone(plan["backup"])
        self.assertEqual(plan["steps"], [])
        self.assertIn("safe", plan["skipped"]["R1"])
        review, _ = self.save(*rows, self.new("12:00", "13:00"))
        plan = self.prepare(review, {"all": True})
        self.assertEqual([step["row"] for step in plan["steps"]], ["R3"])
        self.assertEqual(set(plan["skipped"]), {"R1", "R2"})

    def test_one_second_repair_checks_both_entries_but_only_writes_one(self):
        self.entries[1]["start"] = at("09:59:59")
        review, text = self.save(*(self.change("update", key, overlap="B") for key in (1, 2)))
        self.assertIn("| unchanged | keep, overlap B |", text)
        self.assertEqual(self.prepare(review, {"rows": ["R1"]})["steps"], [])
        self.assertEqual(self.prepare(review, {"all": True}, protected=[2])["steps"], [])
        stale = [self.entries[0], dict(self.entries[1], at="v2")]
        self.assertEqual(self.prepare(review, {"all": True}, entries=stale)["steps"], [])
        plan = self.prepare(review, {"all": True})
        self.assertEqual([step["row"] for step in plan["steps"]], ["R1"])
        args = dict(review=review, backup=plan["backup"], done={}, protected=[])
        self.review("recheck", fail="changed", entries=stale, **args)
        step = self.review("recheck", entries=self.entries, **args)["step"]
        service = Toggl(self.entries)
        args["done"]["R1"] = service.send(step)
        result = self.review("verify", entries=service.read(), **args)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["logged_seconds"][DAY]["actual"], 7200)

    def split(self):
        return [self.change("update", 1, split="A", description="#1 a"),
                self.change("create", split="A", description="FD#2 b")]

    def test_approval_covers_exactly_what_the_user_named(self):
        review, _ = self.save(*self.split(), self.change("delete", 2))
        needs_own = "a deletion needs its own approval by row"
        for approval, steps, skipped in [
            ({"all": True}, ["R2", "R1"], {"R3": needs_own}),
            ({"days": [DAY]}, ["R2", "R1"], {"R3": needs_own}),
            ({"deletes": ["R3"]}, ["R3"], {"R1": "not approved", "R2": "not approved"}),
            ({"rows": ["R1", "R3"]}, [], {"R1": "split A needs R2 as well", "R2": "not approved", "R3": needs_own}),
            ({}, [], {"R1": "not approved", "R2": "not approved", "R3": needs_own}),
        ]:
            with self.subTest(approval=approval):
                result = self.prepare(review, approval)
                self.assertEqual([step["row"] for step in result["steps"]], steps)
                self.assertEqual(result["skipped"], skipped)
                self.assertEqual(result["backup"] is None, not steps)
        for message, approval in [("invalid approval", {"all": "false"}), ("invalid approval", {"everything": True}),
                                  ("delete rows", {"deletes": ["R1"]}), ("unknown approval", {"rows": ["R9"]}),
                                  ("outside the review", {"days": [NEXT]}), ("arrays", {"rows": "R1"})]:
            with self.subTest(approval=approval):
                self.review("prepare", fail=message, review=review, approval=approval, entries=self.entries)

    def test_backup_holds_the_fresh_range(self):
        review, _ = self.save(*self.split())
        fresh = [*self.entries, self.record(3, "15:00", "16:00")]
        one, two = (self.prepare(review, {"all": True}, fresh) for _ in range(2))
        self.assertNotEqual(one["backup"], two["backup"])
        self.assertTrue(Path(one["backup"]).is_relative_to(self.home))
        self.assertEqual(json.loads(Path(one["backup"]).read_text(encoding="utf-8"))["entries"], fresh)
        self.assertEqual(one["drift"], {"new": [3], "missing": [], "changed": []})

    def test_drift_protection_and_new_time_drop_whole_groups(self):
        review, _ = self.save(*self.split(), self.change("update", 2, description="#5 b"))
        cases = [
            ([{**self.entries[0], "at": "v2"}, self.entries[1]], {}, "entry 1 changed or disappeared since the review"),
            ([self.entries[1]], {}, "entry 1 changed or disappeared since the review"),
            ([*self.entries, self.record(3, "09:40", "09:50")], {}, "entry 3 also overlaps split A"),
            (self.entries, {"protected": [1]}, "protected"),
        ]
        for fresh, fields, reason in cases:
            with self.subTest(reason=reason, fields=fields):
                result = self.prepare(review, {"all": True}, fresh, **fields)
                self.assertEqual([step["row"] for step in result["steps"]], ["R3"])
                self.assertEqual(result["skipped"]["R1"], reason)
                self.assertIn("R2", result["skipped"])
        result = self.prepare(review, {"all": True}, protected=[DAY])
        self.assertEqual((result["steps"], set(result["skipped"].values())), ([], {"protected"}))

    def test_partial_approval_never_adds_overlap_and_reports_lost_time(self):
        shift = [self.change("update", 1, stop="10:30"), self.change("update", 2, start="10:30")]
        review, _ = self.save(*shift)
        result = self.prepare(review, {"rows": ["R1"]})
        self.assertEqual((result["steps"], result["skipped"]["R1"]), ([], "would overlap entry 2"))
        result = self.prepare(review, {"rows": ["R2"]})
        self.assertEqual((len(result["steps"]), result["loses_time"]), (1, [DAY]))
        self.assertEqual(result["logged_seconds"], {DAY: [7200, 5400]})
        self.assertEqual(self.prepare(review, {"all": True})["loses_time"], [])
        review, _ = self.save(*({**row, "group": "C"} for row in shift))
        self.assertEqual(self.prepare(review, {"rows": ["R2"]})["skipped"]["R2"], "group C needs R1 as well")
        steps = self.prepare(review, {"all": True})["steps"]
        self.assertEqual([step["row"] for step in steps], ["R1", "R2"])

    def test_day_approval_cannot_change_another_berlin_day(self):
        review, _ = self.save(self.new("23:30", "24:30"), to=NEXT)
        partial = self.prepare(review, {"days": [DAY]})
        self.assertEqual(partial["skipped"], {"R1": f"also changes {NEXT}, not approved"})
        full = self.prepare(review, {"days": [DAY, NEXT]})
        self.assertEqual([step["row"] for step in full["steps"]], ["R1"])

    def test_an_applied_create_is_not_sent_again(self):
        review, _ = self.save(self.new("12:00", "13:00"))
        result = self.prepare(review, {"all": True}, [*self.entries, self.record(88, "12:00", "13:00")])
        self.assertEqual((result["steps"], result["skipped"]), ([], {"R1": "would overlap entry 88"}))

    def test_interrupted_split_is_compared_to_both_approved_rows(self):
        review, _ = self.save(*self.split())
        plan = self.prepare(review, {"all": True})
        service = Toggl(self.entries)
        created = service.send(plan["steps"][0])
        result = self.review("verify", review=review, backup=plan["backup"], entries=service.read(),
                             done={"R2": created}, failed=["R1"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["logged_seconds"][DAY], {"expected": 7200, "actual": 9000})
        self.assertEqual(result["failed"], ["R1"])
        self.assertEqual(result["not_done"], ["R1"])
        self.assertIn("stop", [problem["problem"] for problem in result["problems"]])

    def test_recheck_blocks_shortening_when_the_created_duration_is_wrong(self):
        review, _ = self.save(*self.split())
        plan = self.prepare(review, {"all": True})
        service = Toggl(self.entries)
        created = service.send(plan["steps"][0])
        service.entries[created]["duration"] = 1
        self.review("recheck", fail=f"entry {created} changed", review=review, backup=plan["backup"],
                    entries=service.read(), done={"R2": created}, protected=[])

    def test_verification_separates_unapproved_skipped_and_unconfirmed(self):
        review, _ = self.save(self.change("update", 1, description="#5 a"), self.change("delete", 2))
        plan = self.prepare(review, {"all": True})
        service = Toggl(self.entries)
        service.send(plan["steps"][0])
        args = dict(review=review, entries=service.read(), backup=plan["backup"])
        result = self.review("verify", done={"R1": 1}, **args)
        self.assertTrue(result["ok"])
        self.assertEqual(result["not_done"], [])
        self.assertEqual(result["unapproved"], ["R2"])
        self.review("verify", fail="not prepared", done={"R2": 2}, **args)
        plan = self.prepare(review, {"all": True, "deletes": ["R2"]}, protected=[2])
        args["backup"] = plan["backup"]
        result = self.review("verify", done={"R1": 1}, **args)
        self.assertFalse(result["ok"])
        self.assertEqual(result["skipped"], {"R2": "protected"})
        self.assertEqual(result["logged_seconds"][DAY], {"expected": 3600, "actual": 7200})
        self.review("verify", fail="not prepared", done={"R2": 2}, **args)

    def test_missing_create_counts_toward_expected_time_without_inventing_an_id(self):
        review, _ = self.save(self.new("12:00", "13:00"))
        plan = self.prepare(review, {"all": True})
        result = self.review("verify", review=review, backup=plan["backup"], entries=self.entries, done={})
        self.assertFalse(result["ok"])
        self.assertEqual(result["not_done"], ["R1"])
        self.assertEqual(result["logged_seconds"][DAY], {"expected": 10800, "actual": 7200})

    def test_recheck_blocks_new_drift_protection_and_conflicts(self):
        review, _ = self.save(self.change("delete", 1), self.new("12:00", "13:00"))
        plan = self.prepare(review, {"deletes": ["R1"]})
        args = dict(review=review, backup=plan["backup"], done={}, protected=[])
        fresh = [dict(self.entries[0], at="v2"), self.entries[1]]
        self.review("recheck", fail="changed", entries=fresh, **args)
        self.review("recheck", fail="protected", entries=self.entries, **{**args, "protected": [DAY]})
        args["backup"] = self.prepare(review, {"all": True})["backup"]
        self.review("recheck", fail="changed", entries=self.entries + [self.record(3, "12:00", "12:30")], **args)

    def test_recheck_accepts_only_the_expected_temporary_split_overlap(self):
        review, _ = self.save(*self.split())
        plan = self.prepare(review, {"all": True})
        args = dict(review=review, backup=plan["backup"], done={}, protected=[])
        service = Toggl(self.entries)
        self.review("recheck", fail="order", entries=self.entries, **{**args, "done": {"R1": 1}})
        for step in plan["steps"]:
            self.assertEqual(self.review("recheck", entries=service.read(), **args)["step"], step)
            args["done"][step["row"]] = service.send(step)
            if step["action"] == "create":
                changed = [dict(item, at="edited") if item["id"] == 1 else item for item in service.read()]
                self.review("recheck", fail="changed", entries=changed, **args)
        self.assertIsNone(self.review("recheck", entries=service.read(), **args)["step"])

    def test_backup_cannot_reverse_a_split_or_replace_the_reviewed_target(self):
        review, _ = self.save(*self.split())
        plan = self.prepare(review, {"all": True})
        path = Path(plan["backup"])
        backup = json.loads(path.read_text(encoding="utf-8"))
        changed = [dict(self.entries[0], at="v2"), self.entries[1]]
        for edit in ({"order": ["R1", "R2"]}, {"entries": changed}):
            with self.subTest(field=next(iter(edit))):
                path.write_text(json.dumps({**backup, **edit}), encoding="utf-8")
                self.review("recheck", fail="inconsistent backup", review=review, backup=str(path),
                            entries=edit.get("entries", self.entries), done={}, protected=[])

    def cycle(self, *rows, approval=None, lose_answer_of=None):
        review, _ = self.save(*rows)
        plan, service, done = self.prepare(review, approval or {"all": True}), Toggl(self.entries), {}
        for step in plan["steps"]:
            target = service.send(step)
            if step["row"] != lose_answer_of:
                done[step["row"]] = target

        def verify(entries):
            return self.review("verify", review=review, backup=plan["backup"], entries=entries, done=done)
        return service, verify

    def test_full_cycle_is_confirmed_by_the_final_read(self):
        self.entries.append(self.record(3, "10:59:30", "12:00", tag_ids=None))
        service, verify = self.cycle(*self.split(), self.change("update", 2, overlap="B"),
                                     self.change("update", 3, overlap="B"), self.new("14:00", "15:00"))
        result = verify(service.read())
        self.assertEqual((result["ok"], result["problems"], result["not_done"]), (True, [], []))
        self.assertEqual(result["logged_seconds"][DAY], {"expected": 14400, "actual": 14400})
        other_spelling = [{**item, "start": item["start"].replace("Z", "+00:00"), "tag_ids": item["tag_ids"] or None}
                          for item in service.read()]
        self.assertTrue(verify(other_spelling)["ok"])

    def test_final_read_reveals_every_difference(self):
        service, verify = self.cycle(*self.split())
        entries = service.read()
        entries[0] = {**entries[0], "billable": False}
        extra = self.record(77, "20:00", "21:00")
        result = verify([entries[0], entries[2], extra])
        self.assertFalse(result["ok"])
        self.assertEqual([(item["entry"], item["problem"]) for item in result["problems"]],
                         [(1, "billable"), (2, "missing"), (77, "unexpected")])

    def test_verify_checks_stored_seconds_even_when_timestamps_match(self):
        service, verify = self.cycle(*self.split())
        service.entries[1]["duration"] = 3600
        del service.entries[9001]["duration"]
        result = verify(service.read())
        self.assertFalse(result["ok"])
        self.assertEqual(result["logged_seconds"][DAY], {"expected": 7200, "actual": 7200})
        self.assertEqual(result["problems"], [
            {"entry": 1, "problem": "duration", "expected": 1800, "actual": 3600},
            {"entry": 9001, "problem": "duration", "expected": 1800, "actual": None},
        ])

    def test_verify_uses_elapsed_time_for_closed_entries_only(self):
        self.entries[0]["duration"] = 60
        self.entries.append(self.record(3, "12:00", None, duration=-123))
        service, verify = self.cycle(self.change("update", 1, description="#101 Fix"))
        result = verify(service.read())
        self.assertEqual(result["problems"], [
            {"entry": 1, "problem": "duration", "expected": 3600, "actual": 60},
        ])

    def test_a_create_with_a_lost_answer_is_recognised(self):
        service, verify = self.cycle(self.new("14:00", "15:00"), lose_answer_of="R1")
        result = verify(service.read())
        self.assertEqual(result["problems"], [{"entry": 9001, "problem": "unexpected", "looks_like": "R1"}])
        self.assertEqual(result["not_done"], ["R1"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
