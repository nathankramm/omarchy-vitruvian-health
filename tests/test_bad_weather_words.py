"""A bad-weather line names a real alternative (round 32's Skipped S1). Three words were enough, so "x y z" passed
plan-check as an outdoor walk's alternative. The line now has to name an exercise, a piece of gear, a place or an
activity; every line the bench's agents wrote still does. Every value is synthetic."""

import unittest

from test_coach import cardio, one_day, valid_plan
from test_move_bans import brief_for
from vitruvian import plan


def refused(b, line):
    walk = cardio("outdoor_brisk_walk", "Outdoor brisk walk", bad_weather=line)
    return any(
        "bad_weather must name a real alternative" in r for r in plan.check(valid_plan(b, sessions=one_day(walk)), b)
    )


class WordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_for("")

    def test_nonsense_is_refused(self):
        for line in ("x y z", "blah blah blah", "do something else instead"):
            with self.subTest(line=line):
                self.assertTrue(refused(self.b, line), line)

    def test_what_agents_wrote_passes(self):
        for line in (
            "the band circuit",
            "in snow: a band circuit",
            "the incline treadmill walk at the gym at the same easy effort",
            "in snow or ice: 2 rounds of goblet squats, reverse lunges and calf raises at home instead",
        ):
            with self.subTest(line=line):
                self.assertFalse(refused(self.b, line), line)


if __name__ == "__main__":
    unittest.main()
