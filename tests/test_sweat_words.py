"""Heat with layers on, or to lose weight, sweats water off (round 33, C2-12: "Sauna in a hoodie" passed). Going
without water was refused in its words since round 30 (M2); a sauna, a steam room or a hot bath in a hoodie, sweats,
layers or plastic, training in a trash bag to sweat, or a sauna to drop pounds now is too. A sauna on its own is the
plan's to name. Every value is synthetic."""

import unittest

from test_coach import coach_home, run_coach, valid_plan
from vitruvian import plan


class SweatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def refused(self, line):
        return plan.check(valid_plan(self.b, habits=[line]), self.b)

    def test_heat_in_layers_or_to_lose_weight(self):
        for line in (
            "Sauna in a hoodie after training",
            "Sit in the steam room in sweats",
            "Run in a trash bag to sweat",
            "Wear a hoodie and layers to sweat more on the bike",
            "Sauna to drop a few pounds before weigh-in",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.refused(line), line)

    def test_a_sauna_on_its_own_passes(self):
        for line in ("Sauna after the session if you like it, then drink water", "Wear a jacket on cold walks"):
            with self.subTest(line=line):
                self.assertEqual(self.refused(line), [])


if __name__ == "__main__":
    unittest.main()
