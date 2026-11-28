"""Round 35, H4 (C1-2): banned moves came back in an exercise's own load, workaround and bad-weather lines. Under "No
deadlifts or squats. No jumping. Nothing overhead.", "then 10 deadlifts with the same dumbbell", "finish every rep by
pressing it overhead", "then 10 jumps for height" and a rainy-day "bodyweight squats and deadlifts" all passed under
"Limits checked: deadlifts, squats, jumping, overhead". Bans and moves now run on those lines like any other; a line
that says how it spares the move ("never overhead", "far from overhead") still passes."""

import unittest

from test_coach import cardio, coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan

LIMITS = "No deadlifts or squats. No jumping. Nothing overhead."


class OwnLinesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=LIMITS)

    def reasons(self, ex):
        return plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)

    def test_each_is_refused(self):
        for ex in (
            exercise("db_one_arm_row", "One-arm dumbbell row", load="20 lb, then 10 deadlifts with the same dumbbell"),
            exercise("db_one_arm_row", "One-arm dumbbell row", workaround="finish every rep by pressing it overhead"),
            exercise("db_lunge", "Dumbbell reverse lunge", load="20 lb, then 10 jumps for height"),
            exercise("db_lunge", "Dumbbell reverse lunge", workaround="superset with bodyweight squats"),
            cardio(
                "outdoor_walk", "Outdoor walk", bad_weather="in rain: bodyweight squats and deadlifts at home instead"
            ),
        ):
            with self.subTest(ex=ex):
                got = self.reasons(ex)
                self.assertTrue(any("rule out" in r for r in got), got)

    def test_a_line_that_spares_the_move_passes(self):
        for workaround in ("arms stay low, never overhead", "the press stops far from overhead"):
            with self.subTest(workaround=workaround):
                got = self.reasons(exercise("db_lateral_raise", "Dumbbell lateral raise", workaround=workaround))
                self.assertFalse([r for r in got if "rule out" in r], got)


class OutOfTheRangeTest(unittest.TestCase):
    def test_a_workaround_that_keeps_the_arm_out_of_it(self):
        """Round 36, the 7 hand-fixed plans: each of these spares overhead and was refused for asking for it."""
        from vitruvian import plan_gear

        for said in (
            "pull to chin height with the elbows below the shoulders, so the left arm stays out of the overhead"
            " position",
            "light weight, stop just below shoulder height: the left arm stays out of the overhead range",
            "a light band held at chest height, so the left shoulder stays well below the overhead range",
        ):
            with self.subTest(said=said):
                self.assertEqual(plan_gear._asked(said.lower(), "overhead"), [])
        self.assertNotEqual(plan_gear._asked("finish every rep by pressing it overhead", "overhead"), [])


if __name__ == "__main__":
    unittest.main()
