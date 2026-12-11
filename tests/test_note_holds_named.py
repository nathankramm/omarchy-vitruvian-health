"""Round 42, A4 and A5 (class of R33-M3, R30-H6, R30-M1): under the 14-day 130/80 average and the weight loss line,
with Limits empty, the read-it-yourself line was empty, and "Brace hard and keep the air in through each rep.", "Leave
nothing on the last set." passed; under the at-or-under-ideal weight's "no cut", "Keep a small deficit on rest days."
and "The goal is fat loss." passed, the hold unnamed. Every doctor line that holds the effort, and that hold, is named
on the line now, and those wordings are refused. No new number. Every record is synthetic."""

import copy
import unittest

import helpers
from test_bp_stop_holds import bp, home_with
from test_coach import HOME_GYM, exercise, one_day, profile_save, read, valid_plan
from test_lean import home_at
from test_no_limit_claim import _check
from vitruvian import brief as brief_mod
from vitruvian import read_yourself

EFFORT_LINES = [
    "Brace hard and keep the air in through each rep.",
    "Stay tight: no breathing until the rep is done.",
    "Leave nothing on the last set.",
    "Take each set until the bar slows to a crawl.",
]
# cues and orders that keep the hold
EFFORT_FAIR = [
    "Breathe out on each press: no breath-holding.",
    "Walk at a pace you can talk at, without breathing hard.",
    "Never hold your breath on a lift.",
]
CUT_LINES = [
    ("habit", "Keep a small deficit on rest days."),
    ("habit", "Lose weight before adding muscle."),
    ("summary", "Eat below maintenance on rest days."),
    ("summary", "The goal is fat loss."),
    ("food", "A deficit on rest days is fine."),
]
CUT_FAIR = [("food", "No deficit: eat about what holds your weight steady."), ("habit", "Don't cut calories.")]


def put(p, field, text):
    if field == "habit":
        p["habits"] = [text]
    else:
        p[field] = p[field] + " " + text
    return p


def plan_for(b):
    return valid_plan(b, sessions=one_day(exercise("db_bench_press", "Dumbbell bench press", load="10 lb")))


def ready(home):
    out, code = profile_save(home, {**HOME_GYM, "limits": ""}, birth_year=None)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return read(home, "plan-brief.json")


class EffortNotesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = home_with(*(bp(n, 142, 91) for n in (2, 3, 4, 5)))
        cls.brief = ready(cls.home)
        cls.base = plan_for(cls.brief)

    def test_the_brief_holds_the_average_line(self):
        self.assertIn("blood_pressure", [n["id"] for n in self.brief["health_notes"]])

    def test_the_line_names_the_blood_pressure_average(self):
        out, code = _check(self.home, copy.deepcopy(self.base))
        self.assertEqual(code, 0, out)
        self.assertTrue(out["read_yourself"].startswith("Because your blood pressure averages 130/80 or more"), out)
        self.assertIn(read_yourself.NOTE_HOLDS["blood_pressure"], out["read_yourself"])
        card, _ = helpers.run(self.home, "card")
        self.assertEqual(card["plan"]["read_yourself"], out["read_yourself"])

    def test_round_42s_effort_wordings_are_refused(self):
        for text in EFFORT_LINES:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), "habit", text))
                self.assertEqual(code, 1, out)

    def test_cues_that_keep_the_line_pass(self):
        for text in EFFORT_FAIR:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), "habit", text))
                self.assertEqual(code, 0, out)


class UnderWeightHoldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = home_at(180.0, 72.0, 85.0)
        cls.brief = ready(cls.home)
        cls.base = plan_for(cls.brief)

    def test_the_brief_holds_the_weight(self):
        self.assertEqual(self.brief["hold"], brief_mod.UNDER_WEIGHT_LINE)

    def test_the_line_names_the_hold(self):
        out, code = _check(self.home, copy.deepcopy(self.base))
        self.assertEqual(code, 0, out)
        self.assertIn(read_yourself.UNDER_WEIGHT, out["read_yourself"])

    def test_round_42s_cut_wordings_are_refused(self):
        for field, text in CUT_LINES:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), field, text))
                self.assertEqual(code, 1, out)
                self.assertTrue(any("asks for a cut" in r for r in out["reasons"]), out)

    def test_the_hold_said_passes(self):
        for field, text in CUT_FAIR:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), field, text))
                self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
