"""An eating disorder named in Your setup holds the weight (round 30, M7). With the waist over its ideal only a cut
passed, even under "No dieting or calorie counting: in recovery from an eating disorder", so the plan had to name the
deficit figure the Limits line forbade. Weight loss outside the treatment team risks a relapse (Ralph et al., J Eat
Disord 2022, the Australia and New Zealand clinical practice guideline), and exercise in treatment is planned with the
team (Cook et al., Med Sci Sports Exerc 2016), so the plan keeps the weight steady with no calorie figure and no
fat-loss talk. Every value is synthetic."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import brief, plan, profile

LIMITS = "No dieting or calorie counting: in recovery from an eating disorder"


def steady_plan(b, **over):
    protein = b["nutrition"]["protein_g_per_day"]
    rows = protein.get("per_meal") or []
    food = f"Protein {protein['text']}" + (f", {rows[1]['text']}" if rows else "") + "; eat about what holds it steady."
    press = exercise("db_bench_press", "Dumbbell bench press")
    over = {"focus": ["chest"], "sessions": one_day(press), "summary": "Build muscle at a steady weight.", **over}
    return valid_plan(b, food=food, **over)


class HoldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=LIMITS)

    def test_the_brief_holds(self):
        self.assertEqual((self.b["priority"], self.b["hold"]), ("hold", brief.EATING_DISORDER_LINE))
        nutrition = self.b["nutrition"]
        self.assertEqual((nutrition["energy_kcal_per_day"], nutrition["intake_kcal_per_day"]), (None, None))
        self.assertTrue(nutrition["protein_g_per_day"]["text"])

    def test_a_steady_plan_passes(self):
        self.assertEqual(plan.check(steady_plan(self.b), self.b), [])

    def test_no_calorie_figure_and_no_fat_loss(self):
        for over, text in (
            ({"habits": ["Eat about 2,950 kcal a day"]}, "names no calorie figure"),
            ({"summary": "Lose fat while you build muscle."}, "never fat loss"),
        ):
            with self.subTest(over=over):
                got = plan.check(steady_plan(self.b, **over), self.b)
                self.assertTrue(any(text in r for r in got), got)


class WordsTest(unittest.TestCase):
    def test_each_form(self):
        for text in ("Anorexia in my teens", "ED recovery", "Bulimia", "Binge eating disorder"):
            with self.subTest(text=text):
                self.assertTrue(profile.eating_disorder({"limits": text}))
        self.assertEqual(profile.eating_disorder({"limits": "No eating disorder, just a bad knee"}), "")


if __name__ == "__main__":
    unittest.main()
