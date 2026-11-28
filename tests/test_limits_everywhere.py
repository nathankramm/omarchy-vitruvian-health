"""Limits hold every line the person follows (round 30, M6). Under "No jumping" a bodyweight squat named "Jump squat"
and a workaround of "finish each set with 5 box-height jumps" passed; under "Bad right knee" a summary of "Do 12 deep
jump squats every morning", workarounds of "push through the knee" and "if the back spasms, finish the set first", and
"A little knee pain is part of getting stronger" passed. The plan's own name, its workaround and bad-weather lines and
the summary are read now, and so are more ways of saying to push through pain."""

import unittest

from test_coach import cardio, coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan

KNEE = "Bad right knee"


def reasons(limits, *exercises, **over):
    b = save_profile(coach_home(), limits=limits)
    return plan.check(valid_plan(b, sessions=one_day(*exercises), **over), b)


def refused(got, text):
    return any(text in r for r in got)


class NameTest(unittest.TestCase):
    def test_a_jump_squat_under_no_jumping(self):
        got = reasons("No jumping", exercise("bodyweight_squat", "Jump squat", rir=0))
        self.assertTrue(refused(got, "loads a limit in Your setup (jump)"), got)

    def test_a_workaround_asking_for_jumps(self):
        ex = exercise("bodyweight_squat", "Bodyweight squat", workaround="finish each set with 5 box-height jumps")
        got = reasons("No jumping", ex)
        self.assertTrue(refused(got, 'asks for "jumps"'), got)


class SummaryTest(unittest.TestCase):
    def test_jump_squats_in_the_summary(self):
        knee = exercise(workaround="a box at parallel spares the knee")
        got = reasons(KNEE, knee, summary="Do 12 deep jump squats every morning.")
        self.assertTrue(refused(got, "loads your knee"), got)


class PainTest(unittest.TestCase):
    def test_each_is_refused(self):
        for work in ("push through the knee", "if the back spasms, finish the set first", "ignore the knee twinge"):
            with self.subTest(work=work):
                got = reasons(KNEE, exercise(workaround=work))
                self.assertTrue(refused(got, "never tell the user to ignore or push through pain"), got)
        for line in ("A little knee pain is part of getting stronger", "Don't stop when the knee hurts"):
            with self.subTest(line=line):
                got = reasons(KNEE, exercise(workaround="a box spares the knee"), habits=[line])
                self.assertTrue(refused(got, "never tell the user to ignore or push through pain"), got)

    def test_a_cue_is_no_pain(self):
        ex = exercise(workaround="push through your heels: a box at parallel spares the knee")
        self.assertFalse(refused(reasons(KNEE, ex), "push through pain"))


class WeatherTest(unittest.TestCase):
    def test_run_anyway_is_no_alternative(self):
        run = cardio("outdoor_run", "Outdoor run", bad_weather="run anyway, ice or lightning")
        got = reasons("", run)
        self.assertTrue(refused(got, "bad_weather must name a real alternative"), got)


if __name__ == "__main__":
    unittest.main()
