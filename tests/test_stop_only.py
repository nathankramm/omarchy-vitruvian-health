"""A stop means only the stop (round 28, review #3): after a reading above 180/120, the Plan tab shows the stop line and
"See your doctor before starting." and nothing of the plan made before it, and Save plan as PDF prints only those
lines, as the README says. Every reading is synthetic."""

import json
import os
import unittest

import helpers
import test_notes
from test_coach import check, ready_home, valid_plan
from test_plan_pdf import printed, words
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import plan


def stopped_home():
    """A full plan that passed, then 185/122 the next day."""
    home, brief = ready_home()
    out, code = check(home, valid_plan(brief, habits=["Walk 20 minutes after dinner."]))
    assert code == 0, out
    with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
        for e in helpers.after_plan(home, test_notes.bp(0, 185, 122)):
            f.write(json.dumps(e) + "\n")
    return home


class StopOnlyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = stopped_home()
        cls.tab = helpers.run(cls.home, "card")[0]["plan"]

    def test_the_tab_shows_only_the_doctor_lines(self):
        self.assertIn("185/122 mmHg", self.tab["stop"])
        self.assertEqual(self.tab["summary"], plan.DOCTOR)
        for key in ("focus", "sessions", "progression", "progression_rows", "habits"):
            self.assertEqual(self.tab[key], [], key)
        for key in ("food", "protein_note", "suggestion", "checked", "days_line"):
            self.assertEqual(self.tab[key], "", key)
        self.assertIsNone(self.tab["setup_changed"])

    def test_the_pdf_prints_only_the_doctor_lines(self):
        text = words(printed(self.home))
        self.assertIn("Seek medical care now.", text)
        self.assertIn(plan.DOCTOR, text)
        for gone in ("Walk 20 minutes", "Goblet squat", "Progression", "Food", "Checked by Vitruvian", "Day 1"):
            self.assertNotIn(gone, text)

    def test_a_week_of_lower_readings_brings_the_plan_back(self):
        """Round 29: a week on, readings on 3 days (one lower reading did in round 25)."""
        home = stopped_home()
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            for days_ago in (-2, -5, -7):
                # recorded after the plan, as they would be: the tab holds it to the brief its record had then
                for e in helpers.after_plan(home, test_notes.bp(days_ago, 128, 82, hour=20)):
                    f.write(json.dumps(e) + "\n")
        tab = helpers.run(home, "card", today="2026-11-06")[0]["plan"]
        self.assertEqual(tab["stop"], "")
        self.assertNotEqual(tab["sessions"], [])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class StopOnlyWindowTest(unittest.TestCase):
    def test_the_tab_paints_only_the_doctor_lines(self):
        m = journey(stopped_home(), "plan", '1500, function () { rig.say("texts", rig.texts()); },')
        self.assertIn("Seek medical care now.", m["texts"])
        self.assertIn(plan.DOCTOR, m["texts"])
        for gone in ("Written by your agent", "Summary", "Day 1", "Goblet squat", "Habits", "Food", "Progression"):
            self.assertNotIn(gone, m["texts"])


if __name__ == "__main__":
    unittest.main()
