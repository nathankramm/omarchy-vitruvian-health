"""A doctor line or a gate lab that came after the plan takes its ✓ away (round 33, H4). At 165/105 (or 178/118) the
Plan tab showed "See your doctor soon." above squats at 0 in reserve and 2-minute hard intervals, under the full
"Checked by Vitruvian" line and no "Your numbers changed"; a rewrite in the same terminal was checked against the old
brief; hemoglobin 9.8 after the plan changed nothing. plan-check holds a plan to every doctor line and gate lab the
brief carries, so a plan made before one was never held to it: the tab names the line that came after it (round 65,
plan_flags), the plan is held to today's brief with the line in it, and plan-check rebuilds the brief first. The
Checked line never claimed the line kept (D375): the read-it-yourself line names it."""

import unittest

import helpers
from scenarios import d
from test_coach import check, read, valid_plan
from test_notes import bp
from test_plan_notes import add, card, planned
from vitruvian import views_plan

HIGH = bp(1, 165, 105)
LOW_HB = [helpers.entry("hemoglobin", 9.8, d(1), "document", unit="g/dL", lab_range="13.5-17.5")]


def accepted(entries=()):
    """A home whose plan passed, made with these readings already in the record."""
    home, b = planned(entries)
    out, code = check(home, valid_plan(b))
    assert code == 0, out
    return home, b


class AfterThePlanTest(unittest.TestCase):
    def test_a_160_100_reading_after_the_plan(self):
        home, _ = accepted()
        add(home, helpers.after_plan(home, HIGH))
        tab = card(home)["plan"]
        said = "Since this plan, a blood pressure reading was 160/100 or more"
        self.assertEqual(tab["setup_changed"], {"text": said, "link": views_plan.REWRITE_LINK})
        self.assertIn("blood pressure", tab["read_yourself"])

    def test_a_gate_lab_outside_its_range_after_the_plan(self):
        home, _ = accepted()
        add(home, helpers.after_plan(home, LOW_HB))
        tab = card(home)["plan"]
        said = "Since this plan, your hemoglobin is under the lab's range"
        self.assertEqual(tab["setup_changed"], {"text": said, "link": views_plan.REWRITE_LINK})

    def test_a_plan_made_under_the_line_keeps_its_check(self):
        home, _ = accepted(HIGH + LOW_HB)
        tab = card(home)["plan"]
        self.assertIsNone(tab["setup_changed"])
        self.assertTrue(tab["checked"].startswith("Checked by Vitruvian"), tab["checked"])

    def test_a_line_that_clears_with_the_days_alone_says_nothing(self):
        home, _ = accepted(HIGH)
        later = helpers.run(home, "card", today=d(-60))[0]["plan"]
        self.assertIsNone(later["setup_changed"])


class RewriteTest(unittest.TestCase):
    def test_plan_check_rebuilds_the_brief_before_it_checks(self):
        home, b = planned()
        add(home, HIGH)
        out, code = check(home, valid_plan(b))
        self.assertNotEqual(code, 0, out)
        self.assertTrue(any("health line" in r for r in out["reasons"]), out)
        fresh = read(home, "plan-brief.json")
        self.assertIn("high_blood_pressure", [n["id"] for n in fresh["health_notes"]])


if __name__ == "__main__":
    unittest.main()
