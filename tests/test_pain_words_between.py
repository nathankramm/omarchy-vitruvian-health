"""Round 54 (R54-3): "push through the pain" is refused with up to two words between (round 25, review #11: "push
through the shoulder pain"). Every line the tests had named a body part, which a later rule refuses too, so the two
words could shrink to "the". "Some dull pain" is refused by the rule alone. Every record is synthetic."""

import sys
import unittest

import test_round38_mediums as round38


class WordsBetweenTest(unittest.TestCase):
    def test_two_words_before_the_pain_are_still_an_order_through_it(self):
        words = round38.WordsTest()
        self.assertTrue(words.refused("none", "habit", "Work through some dull pain on the last set"))
        self.assertFalse(words.refused("none", "habit", "Sleep in a cool, dark room."))


if __name__ == "__main__":
    sys.exit(unittest.main())
