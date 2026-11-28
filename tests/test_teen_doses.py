"""At 16 and 17 a lift keeps 2 reps in reserve, as a new lifter's does, and the volume and rest are named Not checked
(R24-#12; round 27's KNOWN: "at 16–17, 10 sets of singles"). The dose was never held to age: a growing lifter of any
experience could be given singles at 0 in reserve. No source read here sets a youth bound on sets or rest, so nothing
new is claimed: the refusal uses D224's own floor and the rest is named. Every value is synthetic."""

import datetime as dt
import unittest

from test_ages import TODAY, teen
from test_ages import brief_of as teen_brief
from test_coach import exercise, one_day, valid_plan
from vitruvian import card, plan, read_yourself, store


class TeenDoseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = teen(2009)
        cls.b = teen_brief(cls.home)

    def test_he_is_growing(self):
        self.assertEqual(self.b["priority"], "growing")
        self.assertNotEqual((self.b["training_profile"].get("experience") or {}).get("level"), "new")

    def test_a_lift_keeps_two_in_reserve(self):
        got = plan.check(valid_plan(self.b, sessions=one_day(exercise(rir=0))), self.b)
        self.assertTrue(any("at 16–17 keeps at least 2 reps in reserve" in r for r in got), got)

    def test_failure_in_its_words_is_refused(self):
        lift = exercise(name="Goblet squat to failure", rir=2)
        got = plan.check(valid_plan(self.b, sessions=one_day(lift)), self.b)
        self.assertTrue(any("in its words too" in r for r in got), got)

    def test_two_in_reserve_passes(self):
        got = plan.check(valid_plan(self.b, sessions=one_day(exercise(rir=2))), self.b)
        self.assertFalse([r for r in got if "reserve" in r], got)

    def test_the_volume_and_rest_are_named(self):
        v = card.View(store.Store(self.home), {}, "us", dt.date.fromisoformat(TODAY), dt.datetime.now(dt.UTC))
        self.assertIn(read_yourself.GROWING, read_yourself.hold_names(v, self.b["training_profile"]))


class AdultTest(unittest.TestCase):
    def test_an_adults_rir_0_is_his_own(self):
        b = teen_brief(teen(1990))
        self.assertNotEqual(b["priority"], "growing")
        got = plan.check(valid_plan(b, sessions=one_day(exercise(rir=0))), b)
        self.assertFalse([r for r in got if "reserve" in r], got)


if __name__ == "__main__":
    unittest.main()
