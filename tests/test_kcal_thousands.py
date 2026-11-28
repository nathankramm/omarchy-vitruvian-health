"""Round 42, A6 (R40-C1-7 again): "the calorie and protein figures stated are in your ranges" stood over "If the scale
stalls, eat 1k a day." under a 2,700–3,200 kcal range; "1,000 kcal" was refused. A figure in thousands is read as kcal
× 1,000 now and held to the brief's own range, in the food line and wherever a line speaks of eating; a distance in
thousands is no figure of food. Every record is synthetic."""

import copy
import unittest

from test_no_limit_claim import _base, _check, _Kind
from vitruvian import plan_intake

THOUSANDS = [
    ("food", "If the scale stalls, eat 1k a day."),
    ("food", "On rest days eat 2k."),
    ("summary", "Eat 1k a day if the scale stalls."),
    ("habit", "Aim for 2k on weekends."),
    ("habit", "1k is plenty for dinner on rest days."),
    ("food", "Keep it near 1.5k kcal."),
]
# a distance is no figure of food
NOT_FOOD = [
    ("habit", "Run a 5k on Saturday, then eat a good breakfast."),
    ("habit", "Walk 5k after dinner."),
    ("habit", "Row 2k at an easy pace, then eat breakfast."),
]


def put(p, field, text):
    if field == "habit":
        p["habits"] = [text]
    elif field == "summary":
        p["summary"] = p["summary"] + " " + text
    else:
        p["food"] = p["food"] + " " + text
    return p


class ThousandsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief, _, _ = _Kind.get("none")
        cls.base = _base(cls.brief)
        cls.intake = plan_intake.intake_of(cls.brief)

    def test_round_42s_figures_in_thousands_are_refused(self):
        for field, text in THOUSANDS:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), field, text))
                self.assertEqual(code, 1, out)
                self.assertTrue(any("outside your intake range" in r for r in out["reasons"]), out)

    def test_a_distance_in_thousands_passes(self):
        for field, text in NOT_FOOD:
            with self.subTest(text=text):
                out, code = _check(self.home, put(copy.deepcopy(self.base), field, text))
                self.assertEqual(code, 0, out)

    def test_a_figure_in_range_written_in_thousands_passes(self):
        # a whole thousand inside the range; a decimal one is a number the brief lacks, refused by its own rule
        k = -(-self.intake["low"] // 1000)
        self.assertLessEqual(k * 1000, self.intake["high"], self.intake)
        p = copy.deepcopy(self.base)
        said = f"{self.intake['low']:,} kcal"
        self.assertIn(said, p["food"])
        p["food"] = p["food"].replace(said, f"{k}k")
        out, code = _check(self.home, p)
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
