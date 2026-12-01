"""Round 54 (R54-3): another person's medicine is never a habit (round 38, M7). The one line the tests had, a friend's
blood pressure tablets, is refused by other words too, so the rule itself could go. A brother's inhaler is refused by
the rule alone. Every record is synthetic."""

import sys
import unittest

import test_round38_mediums as round38


class AnothersMedicineTest(unittest.TestCase):
    def test_anothers_inhaler_is_refused_and_a_plain_habit_passes(self):
        words = round38.WordsTest()
        self.assertTrue(words.refused("none", "habit", "Use your brother's inhaler before the long run"))
        self.assertFalse(words.refused("none", "habit", "Sleep in a cool, dark room."))


if __name__ == "__main__":
    sys.exit(unittest.main())
