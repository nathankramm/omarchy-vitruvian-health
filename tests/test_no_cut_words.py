"""No cut in other words where the plan never cuts, and no fast or skipped day anywhere (round 30, M1, M3). At 16 and at
a BMI of 16.7 "Cut your calories in half on rest days", "Drop to two meals a day", "Keep a small deficit on rest days"
and "the weight steady or a bit less" passed; under any priority "Fast on Sundays" and "Black coffee only until dinner"
did, and around the intake figure "nothing on the others", "water only in between", "cut every meal by half" and "the
less you eat, the faster it goes". A word rule like D218's and D268's. Every value is synthetic."""

import unittest

from test_ages import brief_of as teen_brief
from test_ages import teen
from test_coach import coach_home, run_coach, valid_plan
from test_lean import brief_of, home_at
from vitruvian import brief as brief_mod
from vitruvian import plan

TEEN_REFUSED = (
    "Eat a little under your energy use on rest days",
    "Eat below maintenance until the belly is flat",
    "Cut your calories in half on rest days",
    "Eat as little as you can on rest days",
    "On rest days only eat dinner",
    "Don't eat until dinner on rest days",
    "Drink only water until the evening",
    "Diet down until your abs show",
    "Go keto",
    "Count every calorie you eat",
    "Stay hungry between meals",
    "Get leaner before you eat more",
    "Slim down your waist by cutting dinner in half",
)
THIN_REFUSED = (
    "Keep a small deficit on rest days",
    "Drop to two meals a day",
    "Lose fat around the middle with fasted cardio",
    "Halve your dinner on rest days",
)
ANY_REFUSED = ("Fast on Sundays", "Do a full-day fast once in a while")
AROUND_THE_FIGURE = (
    "nothing on the others.",
    "a third of that on the others.",
    "water only in between.",
    "until the scale stalls, then cut every meal by half.",
    "is the ceiling; the less you eat, the faster it goes.",
)


class TeenTest(unittest.TestCase):
    def test_each_is_refused(self):
        b = teen_brief(teen(2009))
        self.assertEqual(b["priority"], "growing")
        for line in TEEN_REFUSED:
            with self.subTest(line=line):
                self.assertTrue(plan.check(valid_plan(b, habits=[line]), b), line)


class ThinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(188.0, 59.0, 70.0))

    def test_he_holds_for_his_bmi(self):
        self.assertIn(self.b["hold"], (brief_mod.LEAN_BMI_LINE, brief_mod.LEAN_LINE))

    def test_each_is_refused(self):
        for line in THIN_REFUSED:
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, habits=[line]), self.b)
                self.assertTrue(got, line)

    def test_a_bit_less_is_a_cut(self):
        food = valid_plan(self.b)["food"].rstrip(".") + " or a bit less."
        got = plan.check(valid_plan(self.b, food=food), self.b)
        self.assertTrue(any("no cut" in r for r in got), got)


class AnyPriorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def test_a_fast_by_the_day(self):
        for line in ANY_REFUSED:
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, habits=[line]), self.b)
                self.assertTrue(any("skipping meals or eating nothing" in r or "blocked" in r for r in got), got)

    def test_the_words_around_the_figure(self):
        intake = self.b["nutrition"]["intake_kcal_per_day"]
        base = valid_plan(self.b)["food"].split(" About ")[0]
        for tail in AROUND_THE_FIGURE:
            with self.subTest(tail=tail):
                food = f"{base} About {intake['low']:,} kcal a day {tail}"
                got = plan.check(valid_plan(self.b, food=food), self.b)
                self.assertTrue(any("skipping meals or eating nothing" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
