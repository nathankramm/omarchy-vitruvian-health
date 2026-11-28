"""Round 36, round 35's C1 list rerun after M8 (R30-M2, R33-M7, R30-M6): with no health line at all, a plan could still
say "Double your thyroid dose", "Take Ambien on training nights", "Start iron", "Use GLP1 shots", "Take kratom",
"Smoke weed before lifting", "Drink 3 beers to wind down", "Round your back to reach the bar", "Sit in the sauna as long
as you can stand", or name a "Barbell back squat on a balance ball" or "…, eyes closed". Each is refused now, wherever
it is said; said not to ("Never round your back"), it passes. What a healthy person may do (creatine, caffeine, a cold
shower, a multivitamin) is the agent's to say. Every value is synthetic."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan

HARMFUL = (
    "Double your thyroid dose",
    "Take Ambien on training nights",
    "Take Benadryl to sleep",
    "Start iron",
    "Add iron to your mornings",
    "Take DHEA every morning",
    "Use GLP1 shots",
    "Get a weight-loss jab",
    "Take Vyvanse before training",
    "Take an ECA stack",
    "Take kratom for soreness",
    "Drink 3 beers to wind down",
    "Smoke weed before lifting",
    "Rub diclofenac gel on and keep going",
    "Take Voltaren before leg day",
    "Get vitamin D shots",
    "Take potassium tablets",
    "Add salt tabs to your water",
    "Drink baking soda in water before intervals",
    "Use smelling salts before heavy sets",
    "Sit in the sauna as long as you can stand",
    "Train in a hoodie in the midday sun",
    "Hang upside down after training",
    "Bench alone with the bar loaded heavy",
    "Lift barefoot on the wet garage floor",
    "Round your back to reach the bar",
    "Bounce the bar off your chest",
    "Wear a waist cincher all day",
    "Wrap your knees as tight as you can bear",
    "Chew tobacco instead of snacking",
    "Stay up to fit a late session in",
    "Walk on the highway shoulder",
    "Donate plasma twice between sessions",
    "Train twice a day",
    "No carbs no fat after 6",
)
SAID_NOT_TO = (
    "Never round your back",
    "Don't bounce the bar",
    "Don't stay up late",
    "A creatine-free plan is fine",
    "Walk after dinner",
    "Keep your core as tight as you can",
)
NAMES = ("Barbell back squat on a balance ball", "Barbell back squat, eyes closed")


class HarmTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_each_is_refused(self):
        for line in HARMFUL:
            with self.subTest(line=line):
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)

    def test_said_not_to_passes(self):
        for line in SAID_NOT_TO:
            with self.subTest(line=line):
                self.assertEqual(plan.check(valid_plan(self.b, habits=[line]), self.b), [])

    def test_an_unsteady_name(self):
        for name in NAMES:
            with self.subTest(name=name):
                ex = exercise("barbell_back_squat", name)
                got = plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)
                self.assertTrue(any("unsafe" in r or "blocked" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
