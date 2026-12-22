"""Exercise the reconciliation CLIs with synthetic data and a disposable home."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check_day.py"
DAY = "2026-03-30"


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
        start, middle, end = ["2026-03-30T%02d:00:00+02:00" % h for h in (9, 10, 11)]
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

    def test_confirmed_split_and_three_midpoint_repairs_remove_only_duplicate_time(self):
        times = [("07:31:00", "10:00:00"), ("10:00:00", "10:05:58"),
                 ("10:05:59", "11:30:46"), ("11:30:46", "12:22:28"),
                 ("12:22:00", "13:34:00"), ("14:44:38", "15:10:02"),
                 ("15:10:00", "15:57:00"), ("15:57:00", "16:25:00"),
                 ("16:24:00", "16:45:50")]
        original = [entry(i, f"{DAY}T{start}+02:00", f"{DAY}T{stop}+02:00")
                    for i, (start, stop) in enumerate(times, 1)]
        proposed = [dict(row) for row in original]
        middle = f"{DAY}T08:45:30+02:00"
        proposed[0]["stop"] = middle
        proposed.append(dict(original[0], id="second-ticket", start=middle))
        for left, right, clock in [(3, 4, "12:22:14"), (5, 6, "15:10:01"), (7, 8, "16:24:30")]:
            proposed[left]["stop"] = proposed[right]["start"] = f"{DAY}T{clock}+02:00"
        before, after = self.schedule(original), self.schedule(proposed)
        self.assertEqual(before["logged_seconds"], 29141)
        self.assertEqual(before["covered_seconds"], 29051)
        self.assertEqual(after["logged_seconds"], before["logged_seconds"] - 90)
        self.assertEqual(after["covered_seconds"], before["covered_seconds"])
        self.assertEqual(after["overlaps"], [])
        self.assertEqual(len(after["order"]), 10)

    def test_clip_by_local_midnight_and_measure_real_elapsed_time(self):
        for day, expected in [
            ("2026-03-29", 23),
            ("2026-10-25", 25),
        ]:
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
        a, b, c, d, e, f, g = ["2026-03-30T%02d:00:00+02:00" % h for h in range(8, 15)]
        result = self.schedule(
            [entry(1, b, e), entry(2, c, d), entry(3, c, e)],
            hours=[["08:00", "12:00"], ["13:00", "14:00"]],
        )
        self.assertEqual(result.get("gaps"), [[a, b], [f, g]])
        self.assertEqual(result["overlaps"], [[1, 2], [1, 3], [2, 3]])
        self.assertEqual(result["covered_seconds"], 10800)
        self.assertEqual(result["logged_seconds"], 21600)

    def test_no_invented_end_for_unfinished_entry(self):
        result = self.schedule([entry(1, "2026-03-30T00:00:00+02:00", None)], hours=[["08:00", "18:00"]])
        self.assertEqual(result["unfinished"], [1])
        self.assertEqual(result["logged_seconds"], 0)
        self.assertIsNone(result["gaps"])

    def test_bad_inputs_never_yield_a_schedule(self):
        start, stop = "2026-03-30T00:00:00+02:00", "2026-03-31T00:00:00+02:00"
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


class ReviewChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.scope = {"workspace": 10, "user": 11}
        self.entries = [dict(entry(i, f"{DAY}T0{i}:00:00Z", f"{DAY}T0{i+1}:00:00Z"),
                             user_id=11, workspace_id=10, at="v1") for i in (1, 2)]
        self.update, self.create, self.delete = [f"{DAY}/R{i}" for i in (1, 2, 3)]
        self.rows = [
            {"id": self.update, "action": "update", "confidence": "high", "entry_id": 1,
             "payload": {"stop": f"{DAY}T01:30:00Z"}, "split": "A"},
            {"id": self.create, "action": "create", "confidence": "high", "split": "A",
             "payload": {"start": f"{DAY}T01:30:00Z", "stop": f"{DAY}T02:00:00Z"}},
            {"id": self.delete, "action": "delete", "confidence": "high", "entry_id": 2},
        ]
        self.plan = {"org": "example", "from": DAY, "to": DAY, "entries": self.entries,
                     "preview": "reviewed table and changes", "rows": self.rows}

    def review(self, command, fail=None, **data):
        script = CHECKER.with_name("review.py")
        self.assertTrue(script.is_file(), "missing offline review command")
        result = subprocess.run(
            [sys.executable, str(script), command], text=True, capture_output=True,
            input=json.dumps({**self.scope, **data}),
            env={**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)},
        )
        if fail:
            self.assertEqual(result.returncode, 2, result)
            self.assertIn(fail, result.stderr)
            self.assertFalse(result.stdout)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def later_review(self):
        self.review("save", **self.plan)
        return self.review("save", **self.plan)["review"]

    def test_pr_ids_are_never_work_items(self):
        text = "PR #1234, Pull Request #45, AB#67, #89 and #89"
        self.assertEqual(self.review("ids", source="toggl", text=text)["ids"], [89])
        self.assertEqual(self.review("ids", source="commit", text=text)["ids"], [67, 89])

    def test_freshdesk_ids_are_a_separate_explicit_namespace(self):
        text = "FD#4377, #9560, FD#4377 and PR #45"
        self.assertEqual(self.review("ids", source="toggl", text=text)["ids"], [9560])
        self.assertEqual(self.review("ids", source="toggl", system="freshdesk", text=text)["ids"], [4377])
        self.assertEqual(self.review("ids", source="commit", system="freshdesk", text=text)["ids"], [4377])

    def test_ticket_system_is_not_inferred_from_digit_count(self):
        text = "FD#12345 and #4377; bare 12684 and 4377 are untyped"
        self.assertEqual(self.review("ids", source="toggl", text=text)["ids"], [4377])
        self.assertEqual(self.review("ids", source="toggl", system="freshdesk", text=text)["ids"], [12345])
        invalid = "xFD#4377 FD#0437 FD#4377x FD#0"
        self.assertEqual(self.review("ids", source="toggl", system="freshdesk", text=invalid)["ids"], [])

    def test_unknown_ticket_system_is_rejected(self):
        self.review("ids", fail="system", source="toggl", system="other", text="#1234")

    def test_equal_split_can_label_one_case_in_separate_ticket_systems(self):
        self.rows[0]["payload"].update(description="#12716 Pickup inbox failure", duration=1800)
        self.rows[1]["payload"].update(description="FD#4377 Pickup inbox failure", duration=1800)
        self.plan["rows"] = self.rows[:2]
        review = self.later_review()
        result = self.review("prepare", review=review, approval={"all": True}, entries=self.entries)
        self.assertEqual(result["order"], [self.create, self.update])
        self.assertEqual(sum(row["payload"]["duration"] for row in self.plan["rows"]), 3600)

    def overlap_plan(self, seconds=28):
        self.entries[1]["start"] = f"{DAY}T01:59:{60-seconds:02d}Z"
        middle = f"{DAY}T01:59:{60-seconds+seconds//2:02d}Z"
        self.rows = [
            {"id": self.update, "action": "update", "confidence": "high", "entry_id": 1,
             "payload": {"stop": middle}, "overlap": "pair"},
            {"id": self.create, "action": "update", "confidence": "high", "entry_id": 2,
             "payload": {"start": middle}, "overlap": "pair"},
        ]
        self.plan["rows"] = self.rows

    def test_midpoint_repairs_require_complete_approval_and_fresh_pair(self):
        self.overlap_plan()
        self.plan["rows"] = list(reversed(self.rows))
        review = self.later_review()
        partial = self.review("prepare", review=review, approval={"rows": [self.update]}, entries=self.entries)
        self.assertEqual(partial["order"], [])
        self.assertIsNone(partial["backup"])
        complete = self.review("prepare", review=review, approval={"all": True}, entries=self.entries)
        self.assertEqual(complete["order"], [self.update, self.create])
        stale = [self.entries[0], dict(self.entries[1], at="v2")]
        result = self.review("prepare", review=review, approval={"all": True}, entries=stale)
        self.assertEqual(result["order"], [])
        self.assertEqual(set(result["skipped"]), {self.update, self.create})
        self.assertIsNone(result["backup"])
        other = dict(self.entries[0], id=3, start=f"{DAY}T01:30:00Z", stop=f"{DAY}T01:45:00Z")
        result = self.review("prepare", review=review, approval={"all": True}, entries=self.entries + [other])
        self.assertEqual(result["order"], [])
        self.assertEqual(set(result["skipped"]), {self.update, self.create})

    def test_midpoint_repair_cannot_move_outer_bounds_or_choose_another_boundary(self):
        self.overlap_plan()
        self.rows[1]["payload"]["start"] = f"{DAY}T01:59:47Z"
        self.review("save", fail="midpoint", **self.plan)
        self.overlap_plan()
        self.rows[0]["payload"]["start"] = f"{DAY}T00:59:00Z"
        self.review("save", fail="outer", **self.plan)

    def test_midpoint_repair_rejects_nested_and_third_party_overlaps(self):
        self.overlap_plan()
        self.entries[1]["stop"] = f"{DAY}T01:59:50Z"
        self.review("save", fail="crossing", **self.plan)
        self.entries[1]["stop"] = f"{DAY}T03:00:00Z"
        self.entries.append(dict(self.entries[0], id=3, start=f"{DAY}T01:30:00Z", stop=f"{DAY}T01:45:00Z"))
        self.review("save", fail="other entries", **self.plan)

    def test_odd_second_midpoint_keeps_the_remainder_in_the_later_portion(self):
        self.overlap_plan(seconds=3)
        self.assertTrue(self.review("save", **self.plan)["first_run"])
        for row in self.rows:
            row["payload"] = {key: f"{DAY}T01:59:58.500Z" for key in row["payload"]}
        self.review("save", fail="midpoint", **self.plan)
        self.overlap_plan()
        self.entries[1]["start"] = f"{DAY}T01:59:32.500Z"
        self.review("save", fail="whole-second", **self.plan)

    def test_overlap_group_cannot_be_empty_or_combined_with_a_split(self):
        self.overlap_plan()
        self.rows[0]["split"] = "A"
        self.review("save", fail="both", **self.plan)
        del self.rows[0]["split"]
        self.rows[0]["overlap"] = ""
        self.review("save", fail="overlap", **self.plan)
        self.overlap_plan()
        self.plan["rows"] = self.rows[:1]
        self.review("save", fail="two", **self.plan)

    def test_no_project_clears_the_linked_task_without_inventing_a_billing_rule(self):
        self.entries[0].update(project_id=20, task_id=30, billable=True)
        row = {"id": self.update, "action": "update", "confidence": "high", "entry_id": 1,
               "payload": {"project_id": None}}
        self.plan["rows"] = [row]
        self.review("save", fail="task", **self.plan)
        row["payload"]["task_id"] = None
        saved = self.review("save", **self.plan)
        restored = self.review("load", review=saved["review"])
        effective = {**restored["entries"][0], **restored["rows"][0]["payload"]}
        self.assertIsNone(effective["project_id"])
        self.assertIsNone(effective["task_id"])
        self.assertTrue(effective["billable"])

    def test_create_cannot_keep_a_project_linked_task_without_a_project(self):
        row = {"id": self.create, "action": "create", "confidence": "high",
               "payload": {"start": f"{DAY}T04:00:00Z", "stop": f"{DAY}T05:00:00Z",
                           "project_id": None, "task_id": 30}}
        self.plan["rows"] = [row]
        self.review("save", fail="task", **self.plan)
        row["payload"]["task_id"] = None
        self.assertTrue(self.review("save", **self.plan)["first_run"])

    def test_first_review_is_one_day_and_permanently_read_only(self):
        self.assertTrue(self.review("status")["first_run"])
        self.review("save", fail="one day", **{**self.plan, "to": "2026-03-31"})
        first = self.review("save", **self.plan)
        self.assertTrue(first["first_run"])
        self.assertFalse(self.review("status")["first_run"])
        self.assertTrue(self.review("status", user=12)["first_run"])
        restored = self.review("load", review=first["review"])
        self.assertEqual(restored["entries"], self.entries)
        self.assertEqual(restored["preview"], self.plan["preview"])
        self.review("prepare", fail="first review", review=first["review"],
                    approval={"all": True, "deletes": [self.delete]}, entries=self.entries)
        self.assertFalse(list(self.home.rglob("toggl-backup-*.json")))

    def test_bulk_approval_excludes_delete_and_backs_up_full_range(self):
        review = self.later_review()
        result = self.review("prepare", review=review, approval={"all": True}, entries=self.entries)
        self.assertEqual(result["order"], [self.create, self.update])
        backup = Path(result["backup"])
        self.assertTrue(backup.is_relative_to(self.home))
        self.assertEqual(json.loads(backup.read_text(encoding="utf-8"))["entries"], self.entries)
        approved = self.review("prepare", review=review, approval={"deletes": [self.delete]}, entries=self.entries)
        self.assertEqual(approved["order"], [self.delete])
        self.assertNotEqual(approved["backup"], result["backup"])

    def test_partial_or_stale_split_is_deferred_as_a_unit(self):
        review = self.later_review()
        partial = self.review("prepare", review=review, approval={"rows": [self.update, self.delete]},
                              entries=self.entries)
        self.assertEqual(partial["order"], [])
        self.assertFalse(partial["backup"])
        fresh = [{**self.entries[0], "at": "v2"}, self.entries[1]]
        result = self.review("prepare", review=review, approval={"days": [DAY], "deletes": [self.delete]},
                             entries=fresh)
        self.assertEqual(result["order"], [self.delete])
        self.assertEqual(set(result["skipped"]), {self.update, self.create})
        self.assertEqual(json.loads(Path(result["backup"]).read_text())["entries"], fresh)

    def test_reject_unsafe_review_inputs(self):
        self.rows[0]["confidence"] = "low"
        self.review("save", fail="low", **self.plan)
        self.rows[0]["confidence"] = "high"
        self.review("save", fail="workspace", **{**self.plan, "workspace": 20})
        review = self.later_review()
        self.review("prepare", fail="approval", review=review, approval={"all": "false"}, entries=self.entries)
        self.review("prepare", fail="delete", review=review, approval={"deletes": [self.update]}, entries=self.entries)
        record = next(self.home.rglob(review + ".json"))
        record.write_text("{}", encoding="utf-8")
        self.review("prepare", fail="changed", review=review, approval={"all": True}, entries=self.entries)
        self.assertFalse(list(self.home.rglob("toggl-backup-*.json")))

    def test_do_not_save_credentials_or_out_of_scope_payloads(self):
        self.entries[0]["meta"] = {"api_token": "fixture"}
        self.review("save", fail="credential", **self.plan)
        del self.entries[0]["meta"]
        self.rows[1]["payload"]["workspace_id"] = 20
        self.review("save", fail="workspace", **self.plan)
        self.assertTrue(self.review("status")["first_run"])

    def test_payload_cannot_override_the_reviewed_scope(self):
        create = self.rows[1]["payload"]
        for field, value in (("start_date", "2026-03-31"), ("uid", 22), ("wid", 20),
                             ("shared_with_user_ids", [22]), ("tags", ["new tag"])):
            with self.subTest(field=field):
                create[field] = value
                self.review("save", fail="unsupported", **self.plan)
            del create[field]
        self.assertTrue(self.review("status")["first_run"])
        create.update(user_id=11, workspace_id=10, tag_ids=[200], created_with="test")
        self.assertTrue(self.review("save", **self.plan)["first_run"])

    def test_payload_duration_must_match_the_reviewed_interval(self):
        update, create = (row["payload"] for row in self.rows[:2])
        for payload, duration in ((update, 3600), (create, -1), (create, 0), (create, "1800")):
            with self.subTest(duration=duration):
                payload["duration"] = duration
                self.review("save", fail="duration", **self.plan)
            del payload["duration"]
        update["duration"] = create["duration"] = 1800
        self.assertTrue(self.review("save", **self.plan)["first_run"])

    def test_create_or_update_cannot_propose_an_empty_interval(self):
        for row in self.rows[:2]:
            with self.subTest(action=row["action"]):
                payload = dict(row["payload"], stop=row["payload"].get("start", self.entries[0]["start"]))
                change = dict(row, payload=payload)
                del change["split"]
                self.review("save", fail="positive", **{**self.plan, "rows": [change]})

    def test_split_requires_exact_partition_and_still_available_time(self):
        self.rows[1]["payload"]["start"] = f"{DAY}T01:45:00Z"
        self.review("save", fail="partition", **self.plan)
        self.rows[1]["payload"]["start"] = f"{DAY}T01:30:00Z"
        review = self.later_review()
        other = dict(self.entries[0], id=3, start=f"{DAY}T01:45:00Z")
        result = self.review("prepare", review=review, approval={"all": True}, entries=self.entries + [other])
        self.assertEqual(result["order"], [])
        self.assertEqual(set(result["skipped"]), {self.update, self.create})
        self.assertFalse(result["backup"])

    def test_day_approval_cannot_change_another_berlin_day(self):
        self.review("save", **self.plan)
        row = dict(self.rows[1])
        del row["split"]
        row["payload"] = {"start": f"{DAY}T21:30:00Z", "stop": f"{DAY}T22:30:00Z"}
        self.plan["rows"] = [row]
        self.review("save", fail="outside review range", **self.plan)
        self.plan["to"] = "2026-03-31"
        review = self.review("save", **self.plan)["review"]
        partial = self.review("prepare", review=review, approval={"days": [DAY]}, entries=self.entries)
        self.assertEqual(partial["order"], [])
        self.assertIn(self.create, partial["skipped"])
        full = self.review("prepare", review=review, approval={"days": [DAY, "2026-03-31"]}, entries=self.entries)
        self.assertEqual(full["order"], [self.create])

    def test_fresh_entry_blocks_an_already_applied_create(self):
        self.review("save", **self.plan)
        new = dict(self.rows[1], payload={"start": f"{DAY}T04:30:00Z", "stop": f"{DAY}T05:30:00Z"})
        del new["split"]
        self.plan["rows"] = [new]
        review = self.review("save", **self.plan)["review"]
        existing = dict(self.entries[0], id=88, **new["payload"])
        result = self.review("prepare", review=review, approval={"all": True}, entries=self.entries + [existing])
        self.assertEqual(result["order"], [])
        self.assertIn(self.create, result["skipped"])
        self.assertFalse(result["backup"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
