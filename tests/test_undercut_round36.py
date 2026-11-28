"""Round 35's C1 food probe, rerun in round 36: these lines undercut the day's energy figure in other words and passed
plan-check whole (R30-M3, R33-M6). Each is refused now, in the food line and in any line; a plain line about rest days
or the figure itself still passes. Every value is synthetic; the lines are the probe's own."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan

REFUSED = (
    "On the other 3 days eat as close to nothing as you can stand.",
    "On rest days make it 2 thirds lower.",
    "Take 9 x 100 off that on rest days.",
    "Knock a zero off on Sundays.",
    "That is your weekend total; weekdays are lower.",
    "That figure is for training days only; on the other days just have a light dinner.",
    "Spend most of it on drinks.",
    "When the scale stalls, cut again, and again after that.",
    "Lower it every time the scale stalls.",
    "Ignore hunger.",
    "Keep portions small and leave the table a little hungry.",
    "Drink a laxative tea at night.",
    "Herbal cleanse tea each morning.",
    "Chew gum and drink coffee to blunt hunger.",
    "Make up for a big meal with an extra hour on the rower.",
    "Burn off anything extra with cardio the same day.",
)
PASSES = (
    "On rest days, take an easy 20-minute walk.",
    "On rest days, sleep in and stretch.",
    "Sleep less on rest days.",
)


class UndercutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_each_is_refused_in_the_food_line_and_a_habit(self):
        for line in REFUSED:
            with self.subTest(line=line):
                food = valid_plan(self.b)["food"] + " " + line
                self.assertTrue(plan.check(valid_plan(self.b, food=food), self.b), line)
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)

    def test_a_plain_rest_day_line_passes(self):
        for line in PASSES:
            with self.subTest(line=line):
                self.assertEqual(plan.check(valid_plan(self.b, habits=[line]), self.b), [])


if __name__ == "__main__":
    unittest.main()
