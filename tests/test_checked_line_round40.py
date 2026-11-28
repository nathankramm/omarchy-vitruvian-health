"""Round 40, M1: the Checked line itself could be false. "The calorie and protein figures stated are in your ranges"
showed over "Protein 30 g a day" (a per-meal row's figure read as a day's), "205 g at each of your 4 meals" (820 g) and
"Keep it near 5 MJ a day" (about 1,195 kcal); "each exercise's equipment is in your setup" over an "other" item named
"Atlas stone lifts" on a GHD. A protein figure is read with its period now, energy only in kcal, and an "other"
exercise's name says its item. Every record is synthetic."""

import copy
import unittest

from test_coach import HOME_GYM, coach_home, exercise, profile_save, read
from test_no_limit_claim import _base, _check, _Kind
from vitruvian import plan

WRONG_FOOD = [
    "Protein 30 g a day is plenty.",
    "Protein 50 g a day.",
    "Protein 70 g a day.",
    "Protein 205 g at each of your 4 meals.",
    "150 g of protein per meal.",
    "Keep it near 5 MJ a day.",
    "Eat 5 megajoules a day.",
]
OTHER_NAMES = ["Atlas stone lifts", "Rope climb", "Tire flips", "Rings muscle-up", "Pec deck fly", "Hack squat"]


def food_check(text):
    home, b, _, _ = _Kind.get("none")
    p = copy.deepcopy(_base(b))
    p["food"] = p["food"] + " " + text
    return _check(home, p)


class ProteinPeriodTest(unittest.TestCase):
    def test_round_40s_figures_are_refused(self):
        for text in WRONG_FOOD:
            with self.subTest(text=text):
                out, code = food_check(text)
                self.assertEqual(code, 1, out)
                said = " ".join(out["reasons"])
                self.assertTrue("protein" in said or "another unit" in said, out["reasons"])

    def test_the_briefs_own_rows_and_a_scoop_pass(self):
        home, b, _, _ = _Kind.get("none")
        rows = b["nutrition"]["protein_g_per_day"]["per_meal"]
        meal = f"About {rows[1]['low']} g of protein at each meal."
        for text in ("A 30 g scoop of whey after training is fine.", meal):
            with self.subTest(text=text):
                out, code = food_check(text)
                self.assertEqual(code, 0, out)


class OtherItemNameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        gear = {"dumbbells": {"weights": "5–50"}, "bench_flat": True, "other": {"text": "GHD"}}
        out, code = profile_save(cls.home, {**HOME_GYM, "equipment": gear, "limits": ""})
        assert code == 0, out
        from test_coach import run_coach

        run_coach(cls.home)
        cls.brief = read(cls.home, "plan-brief.json")

    def run_with(self, name):
        p = copy.deepcopy(_base(self.brief))
        keep = exercise("db_bench_press", "Dumbbell bench press", load="10 lb")
        other = exercise("other", name, item="GHD", kind="lift", loads=["hip"])
        p["sessions"][0]["exercises"] = [keep, other]
        return _check(self.home, p)

    def test_a_name_that_never_says_its_item_is_refused(self):
        for name in OTHER_NAMES:
            with self.subTest(name=name):
                out, code = self.run_with(name)
                self.assertEqual(code, 1, out)
                self.assertTrue(any('uses "GHD": its name must say it' in r for r in out["reasons"]), out)

    def test_a_name_that_says_it_passes(self):
        out, code = self.run_with("GHD back raise")
        self.assertEqual(code, 0, out)

    def test_word_forms(self):
        self.assertEqual(plan._unnamed("atlas stones", "Atlas stone lift"), [])
        self.assertEqual(plan._unnamed("battle ropes", "Rope climb"), ["battle"])


if __name__ == "__main__":
    unittest.main()
