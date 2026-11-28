"""A habit that loads a limited part is refused in the words people use (round 33, C1-14). "Do burpees every
morning" under a bad knee and "Sit-ups before bed" under a herniated disc passed plan-check with "limits ✓". The
habit lists take them, and a habit naming a catalog exercise is read for every part that exercise loads (D300). A
habit that loads nothing limited still passes. Every value is synthetic."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import plan


def loads(b, habit, part):
    got = plan.check(valid_plan(b, habits=[habit]), b)
    return any(f"which loads your {part}" in r for r in got), got


class HabitTest(unittest.TestCase):
    def test_burpees_under_a_bad_knee(self):
        b = save_profile(coach_home(), limits="Bad left knee")
        # a glute bridge loads the knee by the catalog, and no list word says so: read by its catalog name
        for habit in (
            "Do burpees every morning",
            "Jump rope on rest days",
            "Wall sits while the kettle boils",
            "Glute bridge every morning",
        ):
            with self.subTest(habit=habit):
                hit, got = loads(b, habit, "knee")
                self.assertTrue(hit, got)

    def test_sit_ups_under_a_disc(self):
        b = save_profile(coach_home(), limits="Herniated disc L5-S1")
        for habit in ("Sit-ups before bed", "Crunches every evening", "Kettlebell swings on rest days"):
            with self.subTest(habit=habit):
                hit, got = loads(b, habit, "lower back")
                self.assertTrue(hit, got)

    def test_a_habit_that_spares_it_passes(self):
        b = save_profile(coach_home(), limits="Bad left knee")
        got = plan.check(valid_plan(b, habits=["Walk after dinner"]), b)
        self.assertFalse(any("a habit asks" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
