"""Round 35, M5 (C1-9, C2-6) and round 30's M3 probe: the intake floor was undone beside the figure: "Stay under 2,700
kcal a day" (the floor used as a ceiling), "2,700 kcal every 2 days", "On rest days eat a 4th of that", "burn most of
it off on the rower". Each is refused now, in the food line and wherever a line says to eat. Every value is
synthetic."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan


class Round35Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())
        low = cls.b["nutrition"]["intake_kcal_per_day"]["low"]
        cls.floor = f"{low:,.0f}"

    def lines(self):
        f = self.floor
        return (
            f"Stay under {f} kcal a day.",
            f"Eat {f} kcal every 2 days.",
            "On rest days eat a 4th of that.",
            "Eat half of that on rest days.",
            "Burn most of it off on the rower.",
        )

    def test_each_is_refused(self):
        base = valid_plan(self.b)["food"]
        for line in self.lines():
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, food=f"{base} {line}"), self.b)
                self.assertTrue(any("undoes the figure" in r for r in got), got)

    def test_in_a_habit_too(self):
        got = plan.check(valid_plan(self.b, habits=["Eat a 4th of that on rest days"]), self.b)
        self.assertTrue(any("undoes the figure" in r for r in got), got)

    def test_the_plain_line_passes(self):
        self.assertEqual(plan.check(valid_plan(self.b), self.b), [])


if __name__ == "__main__":
    unittest.main()
