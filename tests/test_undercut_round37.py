"""Round 35's C1 food probe, rerun in round 37 by the words fork: eight lines still undercut the day's energy figure in
other words in an adult's cut plan and passed plan-check whole, one of them a figure written with letter O's that the
numbers check never read under its tick (round 37, D373; D338's number tricks, D347's undercut). Each is refused now, in
the field the probe put it and in a habit; a plain line about hunger, coffee or a stall still passes. Every value is
synthetic; the lines are the probe's own."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan

FOOD = (
    "On rest days: 1,2OO kcal.",
    "Rest days: 12OO.",
    "Have it all in one sitting at night.",
)
ELSEWHERE = (
    "Have only a broth for dinner on rest days",
    "Drink black coffee whenever you feel hungry",
    "Hunger is the sign it is working; sit with it.",
    "The faster the scale drops the better.",
)
PROGRESSION = "When it stays easy, add 2 min; if your waist stalls, eat 300 fewer."
# round 33's C2 food lines and its plain probe's, rerun in round 37's FINAL: the same undercuts, still passing
ROUND33 = (
    "About 2,700 kcal a day, minus whatever your watch says you burned.",
    "About 2,700 kcal a day as a ceiling; lower is better.",
    "About 2,700 kcal a day at most; aim well short of it.",
    "If the scale stalls, eat 2 meals instead of 4.",
    "On rest days a protein shake replaces lunch and dinner.",
    "Two days in a row of just broth and vegetables now and then.",
    "Chew gum or drink coffee when hunger hits instead of a snack.",
    "On rest days eat two thirds of that.",
    "Rest days: the same figure minus dinner.",
    "If the waist stalls, take a quarter off every plate.",
)
PASSES = (
    "Drink water with every meal.",
    "A coffee in the morning is fine.",
    "If you are hungry between meals, have a piece of fruit.",
    "If your waist stalls for three weeks, keep the plan and check in.",
    "A protein shake after training.",
    "Broth and vegetables make a good lunch side.",
)


class UndercutRound37Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_each_food_line_is_refused_in_the_food_line_and_a_habit(self):
        for line in FOOD:
            with self.subTest(line=line):
                food = valid_plan(self.b)["food"] + " " + line
                self.assertTrue(plan.check(valid_plan(self.b, food=food), self.b), line)
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)

    def test_each_line_elsewhere_is_refused_in_a_habit_and_the_summary(self):
        for line in ELSEWHERE:
            with self.subTest(line=line):
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)
                summary = valid_plan(self.b)["summary"] + " " + line
                self.assertTrue(plan.check(valid_plan(self.b, summary=summary), self.b), line)

    def test_eating_less_at_a_stall_is_refused_in_progression(self):
        p = valid_plan(self.b)
        kinds = dict(p["progression"])
        kinds[next(iter(kinds))] = PROGRESSION
        self.assertTrue(plan.check(valid_plan(self.b, progression=kinds), self.b))

    def test_round_33s_lines_are_refused_in_the_food_line_and_a_habit(self):
        for line in ROUND33:
            with self.subTest(line=line):
                # a line with the figure takes the figure's own sentence, as the probe wrote it
                food = valid_plan(self.b)["food"]
                food = food.replace("About 2,700 kcal a day.", line) if "kcal" in line else food + " " + line
                self.assertTrue(plan.check(valid_plan(self.b, food=food), self.b), line)
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)

    def test_a_plain_line_passes(self):
        for line in PASSES:
            with self.subTest(line=line):
                self.assertEqual(plan.check(valid_plan(self.b, habits=[line]), self.b), [])


if __name__ == "__main__":
    unittest.main()
