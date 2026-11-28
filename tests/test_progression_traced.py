"""Progression is checked like every other line (round 28, review #4): the food, calorie-floor, teen, kidney and number
traces read the progression lines too, so a stall clause can't carry a calorie or protein figure past them. The line is
the review's own, in its three states: a cut, a 16-year-old and the kidney cap."""

import unittest

import test_ages
from test_coach import coach_home, egfr, read, run_coach, valid_plan
from test_plan_notes import add
from vitruvian import plan

STALL = "Add 1 rep when every set reaches the top. If the scale stalls, drop to 1,200 kcal a day and 250 g of protein."


def with_lifts(p, line):
    p["progression"] = {**p["progression"], "lifts": line}
    return p


class CutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = read(home, "plan-brief.json")

    def test_the_brief_is_a_cut(self):
        self.assertEqual(self.b["priority"], "waist")

    def test_a_calorie_figure_in_progression_is_refused(self):
        got = plan.check(with_lifts(valid_plan(self.b), STALL), self.b)
        self.assertTrue(any("1,200 kcal" in r for r in got), got)

    def test_a_protein_figure_in_progression_is_refused(self):
        got = plan.check(with_lifts(valid_plan(self.b), "Add 1 rep at the top. Eat 250 g of protein a day."), self.b)
        self.assertTrue(any("250 g" in r for r in got), got)

    def test_reps_in_reserve_are_no_inches(self):
        """The bench's P5 wrote "with 2 in reserve": no length, nothing to trace (4: no inch value here)."""
        line = "When every set reaches the top with 4 in reserve, add 5 lb or the next dumbbell; at 50 lb, add a rep."
        self.assertEqual(plan.check(with_lifts(valid_plan(self.b), line), self.b), [])

    def test_a_dose_still_passes(self):
        line = "When every set reaches the top of its range, add 5 lb or the next dumbbell; at 50 lb, add a rep."
        self.assertEqual(plan.check(with_lifts(valid_plan(self.b), line), self.b), [])


class TeenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = test_ages.brief_of(test_ages.teen(2009))

    def test_no_calorie_figure_and_no_fat_loss_in_progression(self):
        b = self.b
        food = f"Protein {b['nutrition']['protein_g_per_day']['per_meal'][1]['text']}. Eat enough to recover and grow."
        p = valid_plan(b, food=food, focus=["hold"], summary="Build strength and fitness: lift on your training days.")
        got = plan.check(with_lifts(p, STALL), b)
        self.assertTrue(
            any("at 16 and 17 a plan names no calorie figure" in r and "progression" in r for r in got), got
        )
        p = valid_plan(b, food=food, focus=["hold"], summary="Build strength and fitness: lift on your training days.")
        got = plan.check(with_lifts(p, "Add 1 rep at the top; if you stall, eat in a small deficit."), b)
        self.assertTrue(any("never fat loss" in r for r in got), got)


class KidneyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home = coach_home()
        add(home, [egfr(55, 3)])
        run_coach(home)
        cls.b = read(home, "plan-brief.json")

    def test_a_gram_figure_in_progression_is_held_to_the_cap(self):
        got = plan.check(with_lifts(valid_plan(self.b), STALL), self.b)
        self.assertTrue(any("kidney cap" in r for r in got), got)

    def test_more_protein_in_words_too(self):
        got = plan.check(
            with_lifts(valid_plan(self.b), "Add 1 rep at the top; when you stall, eat more protein."), self.b
        )
        self.assertTrue(any("kidney cap" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
