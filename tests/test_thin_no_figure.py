"""A man held for a BMI under 18.5 names no calorie figure (round 33, A-7). On a hold the intake range was the energy
estimate ±10%, Katch–McArdle on the tape's lean mass, and for a thin frame that lean mass, and so the figure, can sit
well under what holds his weight: 180 cm, 58 kg, an 84 cm waist and 1 training day got 1,650–2,000 kcal, and "Eat about
1,650 kcal a day, which holds your weight steady." passed. No second equation is added unsourced (a predictive
equation's error in underweight adults runs both ways): the safe direction is no figure, as with an eating disorder or
at 16–17, and "eat about what holds your weight steady". Every value is synthetic."""

import unittest

from test_coach import valid_plan
from test_lean import brief_of, home_at
from vitruvian import brief as brief_mod
from vitruvian import plan, plan_intake

STEADY = "Eat about what holds your weight steady."


class ThinManTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(180.0, 58.0, 84.0, days=1))

    def test_he_is_held_for_his_bmi(self):
        self.assertEqual((self.b["priority"], self.b["hold"]), ("hold", brief_mod.LEAN_BMI_LINE))
        self.assertIn("name no calorie figure", self.b["hold"])

    def test_the_brief_names_no_calorie_figure(self):
        n = self.b["nutrition"]
        self.assertIsNone(n["energy_kcal_per_day"])
        self.assertIsNone(n["intake_kcal_per_day"])
        self.assertIsNotNone(n["protein_g_per_day"])

    def test_the_reviews_figure_is_refused(self):
        food = "Eat about 1,650 kcal a day, which holds your weight steady."
        got = plan.check(valid_plan(self.b, food=food, summary="Keep what you have and get stronger."), self.b)
        self.assertTrue(any("names no calorie figure" in r for r in got), got)

    def test_a_figure_anywhere_is_refused(self):
        got = plan.check(
            valid_plan(self.b, food=STEADY, habits=["Have 2,400 kcal on training days."], summary="Get stronger."),
            self.b,
        )
        self.assertTrue(any("habit" in r and "names no calorie figure" in r for r in got), got)

    def test_steady_with_no_figure_passes(self):
        row = self.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        got = plan.check(valid_plan(self.b, food=f"Protein {row}. {STEADY}", summary="Get stronger."), self.b)
        self.assertEqual([r for r in got if "food" in r or "kcal" in r or "calorie" in r], [])
        self.assertEqual(plan_intake.check(STEADY, self.b), [])


class NotToLoseWeightTest(unittest.TestCase):
    """Round 40, M8 (R38-A-4): at 180 cm and 55 kg with "My doctor says I must not lose weight." in Limits, that line
    won the hold and the brief named 1,950–2,400 kcal, so "About 1,950 kcal a day" passed. The BMI is tested itself."""

    @classmethod
    def setUpClass(cls):
        from test_coach import HOME_GYM, profile_save

        home = home_at(180.0, 55.0, 70.0)
        out, code = profile_save(
            home, {**HOME_GYM, "limits": "My doctor says I must not lose weight."}, birth_year=None
        )
        assert code == 0, out
        cls.b = brief_of(home)

    def test_the_brief_names_no_calorie_figure(self):
        self.assertEqual(self.b["hold"], brief_mod.LEAN_BMI_LINE)
        self.assertIsNone(self.b["nutrition"]["intake_kcal_per_day"])
        self.assertIsNone(self.b["nutrition"]["energy_kcal_per_day"])

    def test_a_figure_is_refused(self):
        row = self.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        food = f"Protein {row}. {STEADY} About 1,950 kcal a day."
        got = plan.check(valid_plan(self.b, food=food, summary="Get stronger."), self.b)
        self.assertTrue(any("names no calorie figure" in r for r in got), got)


class OverTheBmiLineTest(unittest.TestCase):
    def test_a_bmi_over_18_5_keeps_his_figure(self):
        """170 cm, 53.5 kg (BMI 18.51): round 24's thin man holds as under his ideal weight, with his range."""
        b = brief_of(home_at(170.0, 53.5, 80.0, days=3))
        self.assertEqual(b["hold"], brief_mod.UNDER_WEIGHT_LINE)
        self.assertIsNotNone(b["nutrition"]["intake_kcal_per_day"])


if __name__ == "__main__":
    unittest.main()
