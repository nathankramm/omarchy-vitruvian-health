"""A new lifter gets a beginner's effort (round 25, review #12): plan-check holds a lift to 2 or more reps in reserve
for experience "new", and for any lift that loads a limit in Your setup. Failure is no better for gains (Refalo 2023),
2–3 reps in reserve is enough effort (ACSM 2026, Currier et al.), and a new lifter's sense of reps in reserve is still
coarse (Helms 2016). Before, a new lifter's plan passed at 10 × 1–3 with 0 in reserve. The sets have no cap: no source
from 2016 on gives a novice one."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan


def brief(level="3+", limits=""):
    return save_profile(coach_home(), limits=limits, experience={"level": level, "note": ""})


def check(b, *exercises):
    return plan.check(valid_plan(b, sessions=one_day(*exercises)), b)


def says(got, words):
    return any(words in r for r in got)


class NewLifterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief("new")

    def test_zero_in_reserve_is_refused(self):
        got = check(self.b, exercise(sets=10, reps=[1, 3], rir=0))
        self.assertTrue(says(got, "a new lifter keeps at least 2 reps in reserve"), got)

    def test_one_in_reserve_is_refused(self):
        self.assertTrue(says(check(self.b, exercise(rir=1)), "at least 2 reps in reserve"))

    def test_two_in_reserve_passes(self):
        self.assertEqual(check(self.b, exercise(rir=2)), [])

    def test_ten_sets_stay_the_agents(self):
        self.assertEqual(check(self.b, exercise(sets=10, reps=[8, 10], rir=3)), [])


class UnderALimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief("3+", limits="Left shoulder")

    def test_a_lift_on_the_limit_keeps_two(self):
        spare = "a neutral grip spares the left shoulder"
        ex = exercise("db_bench_press", "Dumbbell bench press", rir=0, workaround=spare)
        self.assertTrue(says(check(self.b, ex), "a lift that loads a limit keeps at least 2 reps in reserve"))

    def test_a_lift_off_the_limit_may_go_close(self):
        self.assertEqual(check(self.b, exercise(rir=0)), [])


if __name__ == "__main__":
    unittest.main()
