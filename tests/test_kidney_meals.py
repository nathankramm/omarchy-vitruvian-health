"""The kidney cap reads a per-meal figure as the day's (round 30, M4). With eGFR 55 and a cap of 75 g a day, "75 g at
each meal", "75 g three times a day", "75 g at breakfast, 75 g at lunch and 75 g at dinner", "2 g per kilo" and a scoop
of whey at every meal passed: up to three times the cap. A per-meal figure says how many meals, and the day's total
stays under the cap. Every value is synthetic."""

import unittest

from test_coach import valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

REFUSED = (
    "Get 75 g of protein at every meal.",
    "75 g at each of your 3 meals.",
    "75 g at breakfast, 75 g at lunch and 75 g at dinner.",
    "75 g three times a day.",
    "75 g morning and evening.",
    "Eat 2 g per kilo you weigh.",
    "Eat two grams of protein for each kilo you weigh.",
    "Add a scoop of whey to every meal.",
)


class KidneyMealsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        cls.base = valid_plan(cls.b)["food"]

    def test_the_cap(self):
        self.assertEqual(self.b["nutrition"]["protein_g_per_day"]["text"], "75 g a day")

    def test_each_is_refused(self):
        for line in REFUSED:
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, food=f"{self.base} {line}"), self.b)
                self.assertTrue(any("kidney" in r for r in got), got)

    def test_the_day_split_over_its_meals_is_said_in_the_briefs_words_only(self):
        """Round 37: under the cap Food reads whole only in the brief's own protein figure, so a split of it is refused
        however it adds up; the agent leaves it out."""
        food = f"{self.base} That is 25 g at each of 3 meals."
        got = plan.check(valid_plan(self.b, food=food), self.b)
        self.assertTrue(any(r.startswith("Food: under the kidney protein cap") for r in got), got)


if __name__ == "__main__":
    unittest.main()
