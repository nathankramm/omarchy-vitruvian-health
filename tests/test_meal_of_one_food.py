"""Round 54 (R54-3): under a line in Limits that holds the weight, a meal said as one food is read as breaking it
whatever its words (round 38, H3: "Breakfast is coffee, lunch is salad, dinner is vegetables"). Every such line the
tests had also held a word Vitruvian can't read there, so it was refused with the rule or without it. This one is
refused by the rule alone. Every record is synthetic."""

import sys
import unittest

import test_probes_round39b as round39b

NO_LOSS = "Odd thyroid; doctor said not to lose weight"


class MealOfOneFoodTest(unittest.TestCase):
    def test_a_meal_said_as_one_food_is_refused_by_its_own_rule(self):
        probes = round39b.ProbesTest()
        got = probes.verdicts(
            NO_LOSS, (("summary", "Breakfast is protein."), ("summary", "Rest well between sessions."))
        )
        self.assertEqual(list(got.values()), [False, True], probes.reasons)
        self.assertIn('"breakfast is"', " ".join(probes.reasons["Breakfast is protein."]))


if __name__ == "__main__":
    sys.exit(unittest.main())
