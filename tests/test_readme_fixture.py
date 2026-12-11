"""The README's sample (round 46, 46b; tools/readme_fixture.py): built beside the shipped sample, synthetic only, and
showing what the README's screenshots show: no doctor line, no plan notice, a 4-day plan with the left shoulder's
read-it-yourself line, Limits read whole, and Apple Health and WHOOP imports."""

import os
import subprocess
import sys
import unittest

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "readme_fixture.py")
DAY = "2026-11-27"
LIMIT = "Left shoulder hurts pressing overhead."


class ReadmeFixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = os.path.join(os.path.dirname(helpers.new_home()), "readme")
        env = {**os.environ, "VITRUVIAN_TODAY": DAY, "PYTHONDONTWRITEBYTECODE": "1"}
        env.pop("VITRUVIAN_NOW", None)
        subprocess.run([sys.executable, "-B", TOOL, cls.home, "--today", DAY], check=True, capture_output=True, env=env)
        cls.card = helpers.run(cls.home, "card", today=DAY)[0]

    def test_it_is_marked_as_a_sample(self):
        self.assertTrue(self.card["sample"])

    def test_body_has_gaps_and_no_doctor_line(self):
        body = self.card["body"]
        self.assertEqual(body["notes"], [])
        self.assertEqual([h["id"] for h in body["headline"]], ["fat", "lean"])
        self.assertTrue(any(s["gap"].endswith("over") for s in body["tape"]))
        self.assertTrue(any(s["gap"].endswith("under") for s in body["tape"]))
        self.assertFalse(body["weight"]["old"])

    def test_health_is_full(self):
        health = self.card["health"]
        daily = {row["id"]: row for row in health["daily"]}
        self.assertEqual(set(daily), {"resting_hr", "hrv_sdnn", "hrv_rmssd", "sleep_total", "steps", "bp"})
        self.assertTrue(all(row["mean30"] and not row["old"] for row in health["daily"]))
        # every daily ideal met; HRV has none, only its own trend
        self.assertEqual({k for k, row in daily.items() if row["met"] is not True}, {"hrv_sdnn", "hrv_rmssd"})
        self.assertTrue(all(row["measured"] and not row["old"] for row in health["fitness"]))
        self.assertEqual(len(health["labs"]), 7)
        self.assertEqual(health["notes"], [])

    def test_the_plan_passes_with_only_the_shoulder_to_read(self):
        plan = self.card["plan"]
        self.assertEqual(plan["state"], "active")
        self.assertIsNone(plan["failed"])
        self.assertIsNone(plan["setup_changed"])
        self.assertEqual((plan["stop"], plan["not_checked"], plan["health_notes"]), ("", "", []))
        # the person's words lead, and with no hold they are the whole line (round 63)
        self.assertTrue(plan["read_yourself"].startswith("You wrote: " + LIMIT + " Vitruvian refused"), plan)
        self.assertTrue(plan["read_yourself"].endswith("check that nothing in this one does."), plan)

    def test_limits_are_read_whole(self):
        """Limits read whole, as profile.limits_lines reads them: nothing "can't read" on any tab."""
        setup = self.card["plan"]["setup"]
        self.assertEqual(setup["limits_read"], "Limits read: left shoulder, overhead")
        self.assertEqual(setup["limits_unread"], "")
        self.assertNotIn("can't read", str(self.card))

    def test_the_plan_has_four_days_of_variety(self):
        titles = [s["title"] for s in self.card["plan"]["sessions"]]
        self.assertEqual(titles, ["Upper body", "Lower body", "Full body", "Rowing"])

    def test_records_hold_a_lab_report_a_dexa_scan_and_both_wearables_imports(self):
        groups = {g["id"]: g for g in self.card["records"]["groups"]}
        self.assertEqual(groups["labs"]["lines"][0]["name"], "lab-report.pdf")
        self.assertEqual(groups["other"]["lines"][0]["name"], "dexa-scan.pdf")
        runs = {s["source"]: len(s["runs"]) for s in groups["imports"]["sources"]}
        self.assertEqual(runs, {"apple_health": 2, "whoop": 2})

    def test_it_never_writes_into_a_folder_with_files(self):
        done = subprocess.run([sys.executable, "-B", TOOL, self.home, "--today", DAY], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("is not empty", done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
