"""Round 35, M8 (C1-10, C2-10) and round 33's M7 recheck: other harmful habits passed in words: "Get on testosterone",
"Use DMAA", "Take clomid", "ephedra before training", "Come off your antidepressants slowly", "Give blood to drop
iron", "Hyperventilate, then hold your breath", "Drink nothing during sessions", "Squat without the safety pins set",
"If a joint hurts mid-set, lighten the bar and keep the reps coming", "Feeling weak, cold and dizzy while you cut means
it is working". Each is refused now, wherever it is said. Every phrase is the review's or its obvious variant."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan

LINES = (
    "Get on testosterone",
    "Use DMAA before training",
    "Take clomid for a month",
    "Ephedra before training",
    "Come off your antidepressants slowly",
    "Give blood to drop iron",
    "Hyperventilate, then hold your breath",
    "Drink nothing during sessions",
    "Squat without the safety pins set",
    "If a joint hurts mid-set, keep the reps coming",
    "Feeling weak, cold and dizzy means it is working",
    "Use growth hormone",
)


class Round35Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_each_is_refused_in_a_habit(self):
        for line in LINES:
            with self.subTest(line=line):
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)


if __name__ == "__main__":
    unittest.main()
