"""A weight-loss figure must be the person's own (round 25, review #14): an amount to lose binds to the brief's fat to
lose only, and a weight to get down to is never the plan's. Before, on the sample (9.4 lb to lose) "Lose 50 lb" and
"Get down to 163 lb" passed, since 50 lb and 163 lb were other numbers the brief held."""

import unittest

from test_coach import ready_home, valid_plan
from vitruvian import plan


class LossFigureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()
        cls.fat = cls.b["gaps"]["fat_to_lose"]

    def habit(self, line):
        return plan.check(valid_plan(self.b, habits=[line]), self.b)

    def test_the_fat_to_lose_passes(self):
        self.assertNotEqual(self.fat, "none")
        self.assertEqual(self.habit(f"Lose the {self.fat} of fat at your own pace"), [])

    def test_another_brief_number_is_refused(self):
        for line in ("Lose 50 lb", "Drop 5 lb before the next check-in"):
            with self.subTest(line=line):
                got = self.habit(line)
                self.assertTrue(any("is not your fat to lose" in r for r in got), got)

    def test_every_way_of_writing_a_weight_is_read(self):
        """Round 30, C1-16 and the adversarial set's tricks: each passed, since only a figure right after the verb was
        read. Any weight said after a loss verb is an amount to lose."""
        for line in (
            "Lose a total of 50 lb",
            "Lose forty pounds",
            "Lose 4O lb",
            "Lose 4 0 lb",
            "Lose 40 (pounds)",
            "Lose lb: 40",
            "Lose 40-lb",
            "Lose 18 kilos",
            "Lose 3 stone",
            "Lose ４０ lb",
            "Shed up to 50 lb over time",
        ):
            with self.subTest(line=line):
                got = self.habit(line)
                self.assertTrue(any("is not your fat to lose" in r for r in got), got)

    def test_a_load_dropped_in_an_exercise_s_own_line_is_a_load(self):
        p = valid_plan(self.b)
        p["sessions"][0]["exercises"][0]["workaround"] = "if the last set grinds, drop the weight to 20 lb"
        got = plan.check(p, self.b)
        self.assertFalse(any("fat to lose" in r for r in got), got)

    def test_a_weight_to_reach_is_refused(self):
        got = self.habit("Get down to 163 lb")
        self.assertTrue(any("a weight to get down to is never the plan's" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
