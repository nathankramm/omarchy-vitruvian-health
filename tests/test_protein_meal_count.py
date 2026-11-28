"""Round 42, A7 (R40-C1-7 again): "the calorie and protein figures stated are in your ranges" stood over "70 g a meal
across 5 meals" (350 g a day) and "70 g per sitting, 8 sittings" under 150–205 g a day: a per-meal figure was held to
the widest per-meal row. Said across a number of meals, it is held to the brief's row for that many now, or, with no
such row, its day's total to the daily range. No new number: every bound is the brief's. Every record is synthetic."""

import copy
import unittest

from test_coach import protein_text
from test_no_limit_claim import _base, _check, _Kind


class MealsCountedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief, _, _ = _Kind.get("none")
        cls.base = _base(cls.brief)
        cls.protein = cls.brief["nutrition"]["protein_g_per_day"]

    def food_with(self, protein_line):
        """The plan's food line with its protein part, "Protein …", in other words."""
        p = copy.deepcopy(self.base)
        said = "Protein " + protein_text(self.brief)
        self.assertTrue(p["food"].startswith(said), p["food"])
        p["food"] = protein_line + p["food"][len(said) :]
        return _check(self.home, p)

    def test_round_42s_meal_counts_are_refused(self):
        row3, row5 = self.protein["per_meal"][0], self.protein["per_meal"][2]
        lines = [
            f"Protein {row3['low']}–{row3['high']} g a meal across 3 meals, or {row3['high']} g a meal across 5 meals",
            f"Protein {row5['low']} g a meal; {row3['high']} g per sitting, 8 sittings",
            f"Protein {row3['high']} g per sitting over five sittings",
        ]
        for line in lines:
            with self.subTest(line=line):
                out, code = self.food_with(line)
                self.assertEqual(code, 1, out)
                self.assertTrue(any("across" in r and "meals" in r for r in out["reasons"]), out)

    def test_the_briefs_own_rows_pass(self):
        rows = self.protein["per_meal"]
        for row in rows:
            with self.subTest(row=row["text"]):
                out, code = self.food_with(f"Protein {self.protein['text']}, {row['text']}")
                self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
