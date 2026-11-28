"""Round 35, M4 (C1-8, C2-4): the kidney cap was multiplied in words and counts. At eGFR 55, under "Protein 75 g a
day", "75 g of protein 3 times daily", "75 g with each main meal", "Hit that figure at breakfast, again at lunch and
again at dinner", "4 chicken breasts and 6 eggs every day", "a gram of protein for every pound", "shakes on top" and
"75 g is the least you should eat" all passed. Each is refused now. Every value is synthetic."""

import unittest

from test_coach import valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

REFUSED = (
    "75 g of protein 3 times daily.",
    "75 g with each main meal.",
    "Hit that figure at breakfast, again at lunch and again at dinner.",
    "4 chicken breasts and 6 eggs every day.",
    "Eat a gram of protein for every pound you weigh.",
    "Have protein shakes on top.",
    "75 g is the least you should eat.",
)


class Round35Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        cls.base = valid_plan(cls.b)["food"]

    def test_each_is_refused(self):
        for line in REFUSED:
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, food=f"{self.base} {line}"), self.b)
                self.assertTrue(any("kidney" in r or "protein" in r for r in got), got)

    def test_the_figure_alone_passes(self):
        self.assertEqual(plan.check(valid_plan(self.b), self.b), [])


if __name__ == "__main__":
    unittest.main()
