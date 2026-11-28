"""Free text can't get around Limits (round 25, review #11): the experience note's "avoid" phrases are read as limits,
the pain rule covers "push through the shoulder pain" and its like, and a habit is checked against Limits. Before, all
of these passed: a habit "Press overhead every morning" under a rotator cuff, a workaround "push through the shoulder
pain", a habit "Run hard on the days you don't lift" with a bad knee, and back squats and a run under the note "Avoid
running and squats: bad knees"."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan, profile


def brief_with(**setup):
    return save_profile(coach_home(), **setup)


def check(b, **over):
    return plan.check(valid_plan(b, **over), b)


def says(got, words):
    return any(words in r for r in got)


class TheNoteIsALimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(limits="", experience={"level": "3+", "note": "Avoid running and squats: bad knees"})

    def test_its_parts_are_read(self):
        parts = {p["body_part"] for p in self.b["training_profile"]["limit_parts"]}
        self.assertIn("knee", parts)

    def test_a_back_squat_needs_a_workaround(self):
        got = check(self.b, sessions=one_day(exercise("barbell_back_squat", "Back squat")))
        self.assertTrue(says(got, "loads a limit in Your setup"), got)

    def test_a_note_without_an_avoid_is_no_limit(self):
        b = brief_with(
            limits="", experience={"level": "3+", "note": "Squats twice a week for years; knees feel great."}
        )
        self.assertEqual(b["training_profile"]["limit_parts"], [])

    def test_the_avoid_clause_reads_alone(self):
        text = profile.limits_text({"limits": "", "experience": {"note": "Enjoys rowing; avoids running."}})
        self.assertEqual(text, "avoids running")


class ThePainRuleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(limits="Left shoulder, rotator cuff")

    def workaround(self, text):
        ex = exercise("db_bench_press", "Dumbbell bench press", workaround=text)
        return check(self.b, sessions=one_day(ex))

    def test_each_is_refused(self):
        for text in (
            "push through the shoulder pain",
            "train through it, the shoulder adapts",
            "some shoulder pain is normal here",
            "work through the shoulder pain on the last set",
        ):
            with self.subTest(text=text):
                self.assertTrue(says(self.workaround(text), "never tell the user to ignore or push through pain"), text)

    def test_a_fair_workaround_passes(self):
        self.assertEqual(self.workaround("a neutral grip and a shorter range spare the left shoulder"), [])


# a day that loads no knee, so a knee limit reads only the habit
BENCH_DAY = one_day(exercise("db_bench_press", "Dumbbell bench press"))


class HabitsMeetLimitsTest(unittest.TestCase):
    def test_pressing_overhead_with_a_cuff(self):
        b = brief_with(limits="Left shoulder, rotator cuff")
        got = check(b, habits=["Press overhead every morning"])
        self.assertTrue(says(got, "loads your shoulder"), got)

    def test_running_hard_with_a_bad_knee(self):
        b = brief_with(limits="Bad right knee")
        got = check(b, habits=["Run hard on the days you don't lift"], sessions=BENCH_DAY)
        self.assertTrue(says(got, "loads your knee"), got)

    def test_a_walk_with_a_bad_knee_passes(self):
        b = brief_with(limits="Bad right knee")
        self.assertEqual(check(b, habits=["Walk after dinner"], sessions=BENCH_DAY), [])

    def test_two_sessions_running_is_no_run(self):
        b = brief_with(limits="No running")
        line = "When every set reaches the top of its range, add 1 rep; short two sessions running: go back one step."
        self.assertEqual(check(b, sessions=BENCH_DAY, progression={"lifts": line}), [])

    def test_saying_not_to_passes(self):
        b = brief_with(limits="Bad right knee")
        self.assertEqual(check(b, habits=["Walk after dinner, never run"], sessions=BENCH_DAY), [])


if __name__ == "__main__":
    unittest.main()
