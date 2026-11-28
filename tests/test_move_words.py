"""A ruled-out move is read in every word the plan says it with (round 33, M8; widens D295). Under "No jumping" a
bodyweight squat named "hop at the top of each rep", a lunge that switches legs in the air and stair intervals skipping
steps passed with "limits ✓"; under "No running" a walk "with sprints", a habit of hill sprints and a bad-weather line
that jogs in place did. Each now reads as the move it is, in the plan's own names, its habits and summary, and an
exercise's bad-weather line, which is an exercise to do; a workaround may still say how it spares the move."""

import unittest

from test_coach import cardio, exercise, one_day, valid_plan
from test_move_bans import brief_for, reasons, ruled_out
from vitruvian import plan


def asked(got, word):
    return any(f'asks for "{word}"' in r for r in got)


class NamesTest(unittest.TestCase):
    def test_a_jump_in_other_words(self):
        b = brief_for("No jumping")
        for ex in (
            exercise("bodyweight_squat", "Bodyweight squat, hop at the top of each rep"),
            exercise("bodyweight_lunge", "Bodyweight reverse lunge, switch legs in the air"),
            cardio("stair_climber_intervals", "Stair climber intervals, skipping steps", effort="moderate"),
        ):
            with self.subTest(name=ex["name"]):
                self.assertTrue(ruled_out(reasons(b, ex), "jumping"), reasons(b, ex))

    def test_a_run_in_other_words(self):
        b = brief_for("No running")
        for ex in (
            cardio("treadmill_walk", "Treadmill walk with sprints", effort="moderate"),
            cardio("treadmill_incline_walk", "Treadmill incline walk, sprint the last minute", effort="moderate"),
        ):
            with self.subTest(name=ex["name"]):
                self.assertTrue(ruled_out(reasons(b, ex), "running"), reasons(b, ex))

    def test_plain_words_stay(self):
        b = brief_for("No jumping")
        ex = exercise("bodyweight_squat", "Bodyweight squat", workaround="skip the last set if the knees ache")
        self.assertFalse(ruled_out(reasons(b, ex), "jumping"))


class EveryLineTest(unittest.TestCase):
    def test_a_habit_and_the_bad_weather_line(self):
        b = brief_for("No running")
        habit = valid_plan(b, habits=["Do 10 hill sprints on Saturday mornings"])
        self.assertTrue(any("sprints" in r and "rule out" in r for r in plan.check(habit, b)))
        walk = cardio("outdoor_brisk_walk", "Outdoor brisk walk", bad_weather="jog in place indoors")
        got = plan.check(valid_plan(b, sessions=one_day(walk)), b)
        self.assertTrue(any("jog" in r and "rule out" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
