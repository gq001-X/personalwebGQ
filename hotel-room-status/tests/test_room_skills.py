"""独立测规则边界、公开样例和带版本的人工待办，无需模型或数据库。"""
import json
import unittest
from pathlib import Path

from app.core import CONFIG
from app.demo import public_demo
from app.skills import assess_room, build_handoff, review_is_current
from scripts.export_public_demo import SAMPLE_TIME


class RoomSkills(unittest.TestCase):
    now = 1_800_000_000
    window = CONFIG["app"]["snapshot_hours"] * 3600

    def setUp(self):
        self.case = dict(id="A-103", room="103", version=2, updated=self.now,
                         cleaning="DONE", inspection="PASSED", repair="NOT_APPLICABLE")
        self.checked = dict(case_id="A-103", case_version=2, as_of=self.now,
                            evidence=[{"id": "r1", "version": 1}],
                            **assess_room(self.case, now=self.now))

    def test_complete_means_human_decision(self):
        result = assess_room(self.case, now=self.now)
        self.assertEqual(result["status"], "RECORDS_COMPLETE")
        self.assertTrue(result["needs_human"])
        self.assertIn("授权人员", build_handoff(self.case, result)["tasks"][0])

    def test_cleaning_alone_does_not_clear_inspection(self):
        result = assess_room(dict(self.case, inspection="PENDING"), now=self.now)
        self.assertEqual(result["codes"], ["INSPECTION"])
        self.assertIn("查房", build_handoff(self.case, result)["tasks"][0])

    def test_repair_pending_creates_specific_action(self):
        result = assess_room(dict(self.case, repair="PENDING"), now=self.now)
        self.assertEqual(result["codes"], ["REPAIR"])
        self.assertIn("维修单", build_handoff(self.case, result)["tasks"][0])

    def test_missing_fields_accumulate_and_keep_the_order(self):
        result = assess_room({}, now=self.now)
        self.assertEqual(result["codes"], ["CLEANING", "INSPECTION", "REPAIR", "INVALID_TIME"])
        self.assertEqual(len(build_handoff(self.case, result)["tasks"]), 4)

    def test_non_numeric_missing_or_future_time_is_not_a_fresh_record(self):
        for value in [None, "昨天", True, -1, 0, float("nan"), float("inf"), self.now + 1]:
            with self.subTest(value=value):
                result = assess_room(dict(self.case, updated=value), now=self.now)
                self.assertEqual(result["codes"], ["INVALID_TIME"])

    def test_exactly_twelve_hours_is_valid(self):
        self.assertEqual(self.window, 43200)
        self.assertEqual(assess_room(self.case, now=self.now + self.window)["codes"], [])

    def test_one_second_past_twelve_hours_invalidates_unchanged_draft(self):
        later = self.now + self.window + 1
        self.assertFalse(review_is_current(self.case, self.checked, {"r1": 1}, now=later))
        self.assertEqual(assess_room(self.case, now=later)["codes"], ["EXPIRED"])

    def test_wrong_case_or_replaced_timestamp_is_rejected(self):
        for patch in [{"id": "B-103"}, {"version": 3}, {"updated": self.now - 1}]:
            with self.subTest(patch=patch):
                self.assertFalse(review_is_current(dict(self.case, **patch), self.checked, {"r1": 1}, now=self.now))

    def test_removed_or_changed_rule_is_rejected(self):
        for versions in [{}, {"r1": 2}]:
            self.assertFalse(review_is_current(self.case, self.checked, versions, now=self.now))

    def test_pre_upgrade_run_has_to_pass_current_rules(self):
        self.checked.pop("codes")
        self.assertTrue(review_is_current(self.case, self.checked, {"r1": 1}, now=self.now))
        self.assertFalse(review_is_current(self.case, self.checked, {"r1": 1}, now=self.now + self.window + 1))

    def test_guest_export_matches_python_decisions_and_contains_no_real_tasks(self):
        path = Path(__file__).resolve().parents[1] / "static" / "public-demo.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data, public_demo(as_of=SAMPLE_TIME))
        self.assertEqual(data["handoffs"], [])
        self.assertEqual([c["codes"] for c in data["cases"]], [
            ["INSPECTION"], ["REPAIR"], [], ["INSPECTION", "REPAIR"], ["EXPIRED"]
        ])
        self.assertTrue(all(c["needs_human"] and c["handoff"]["room"] == c["room"]
                            for c in data["cases"]))
