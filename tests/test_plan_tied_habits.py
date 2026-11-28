"""One rule for time around a session (D186): a habit tied to a session counts toward that session's
minutes, however it is phrased. A standalone habit does not. Round 10's P6 passed the check at 69 of 60
minutes on "Walk briskly for 20 minutes after each lifting day"."""

import unittest

from test_coach import check, exercise, one_day, ready_home, valid_plan
from vitruvian import dose

AFTER_FIRST = "After lifting, walk 20 minutes at a pace that leaves you a few words at a time."
MINUTES_FIRST = "Walk briskly for 20 minutes after each lifting day."
STANDALONE = "Take a brisk 20-minute walk on the days you don't lift."
TIED = (
    ("Walk 15 min after every session.", 15),
    ("After each session, walk 15 minutes.", 15),
    ("Row 5 min after each lift.", 5),
    ("Stretch for 10 minutes after your workout.", 10),
    ("Walk 20 minutes after each training day.", 20),
    ("Stretch for 5 minutes after you lift.", 5),
    ("Stretch for 5 minutes after you train.", 5),
    ("Finish each session with a 10-minute walk.", 10),
    ("At the end of each session, walk 10 min.", 10),
    ("A 10-minute post-workout walk.", 10),
    ("Spend 10 minutes on mobility before each session.", 10),
    ("Stretch for 10 minutes following each session.", 10),
    ("A 10-minute pre-workout walk.", 10),
    ("Walk 10 minutes after the gym.", 10),
    ("Stretch 10 minutes after each strength day.", 10),
    ("Walk 10 minutes when you finish lifting.", 10),
    ("End each session with 10 minutes on the bike.", 10),
    ("Walk 10 min after a session.", 10),
    ("Stretch 10 min after your workouts.", 10),
    ("Stretch for 10 mins after training.", 10),
)
ALONE = (
    STANDALONE,
    "Walk 20 minutes after dinner",
    "Walk 20 minutes after dinner on training days.",
    "Walk briskly for 30 min on non-lifting days, for heart and lung fitness.",
    "Take a 10-minute walk after meals to lift your steps toward 8,000.",
    "Walk 30 minutes before breakfast.",
    "Walk 8,000 steps a day.",
    "Walk 20 minutes after each day's last meal.",
    "Walk 20 minutes after the train home.",
)


class TiedMinutesTest(unittest.TestCase):
    def test_both_phrasings_read_the_same(self):
        self.assertEqual(dose.habit_minutes([AFTER_FIRST]), 20)
        self.assertEqual(dose.habit_minutes([MINUTES_FIRST]), 20)

    def test_a_habit_tied_to_a_session_counts(self):
        for habit, minutes in TIED:
            self.assertEqual(dose.habit_minutes([habit]), minutes, habit)

    def test_a_standalone_habit_does_not(self):
        for habit in ALONE:
            self.assertEqual(dose.habit_minutes([habit]), 0, habit)

    def test_a_tied_line_without_minutes_adds_nothing(self):
        self.assertEqual(dose.habit_minutes(["After lifting, practice sitting to the floor."]), 0)

    def test_the_warm_up_the_estimate_holds_adds_nothing(self):
        self.assertEqual(dose.habit_minutes(["Warm up for 5 minutes before lifting."]), 0)
        self.assertEqual(dose.habit_minutes(["Warm up with 3 min of rowing and 2 min of squats before lifting."]), 0)
        self.assertEqual(dose.habit_minutes(["Warm up with 3 min of rowing before lifting."]), 0)

    def test_a_longer_warm_up_adds_what_it_runs_over(self):
        self.assertEqual(dose.habit_minutes(["Warm up for 12 min on the bike before each session."]), 7)

    def test_each_sentence_answers_for_itself(self):
        self.assertEqual(dose.habit_minutes(["Walk 30 minutes on rest days. After lifting, stretch 5 minutes."]), 5)
        self.assertEqual(dose.habit_minutes(["Walk 30 minutes on rest days; after lifting, stretch 5 minutes."]), 5)

    def test_every_minute_figure_in_a_tied_sentence_counts(self):
        self.assertEqual(dose.habit_minutes(["After lifting, walk 20 minutes, then stretch 5 minutes."]), 25)

    def test_every_tied_habit_adds_up(self):
        self.assertEqual(dose.habit_minutes([AFTER_FIRST, STANDALONE, "Stretch for 5 minutes after each session."]), 25)


class PlanCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = ready_home()

    def reasons(self, rest_s, *habits):
        """A session of 5 + 10 × (120 + rest_s) s against the setup's 60 minutes, with these habits."""
        sessions = one_day(exercise(sets=10, reps=30, rest_s=rest_s))
        out, code = check(self.home, valid_plan(self.brief, sessions=sessions, habits=list(habits)))
        return code, out.get("reasons")

    def test_either_phrasing_over_the_setup_is_refused_alike(self):
        over = 'sessions[0] ("Day 1") takes about 70 min with the warm-up and 20 min of habits tied to it'
        for habit in (AFTER_FIRST, MINUTES_FIRST):
            code, reasons = self.reasons(150, habit)
            self.assertEqual(code, 1, habit)
            self.assertIn(f"{over}: Your setup allows 60 min", reasons)

    def test_a_tied_habit_that_fits_passes(self):
        self.assertEqual(self.reasons(90, MINUTES_FIRST), (0, None))

    def test_a_minute_over_is_over(self):
        self.assertEqual(self.reasons(91, MINUTES_FIRST)[0], 1)

    def test_a_standalone_walk_leaves_the_session_alone(self):
        self.assertEqual(self.reasons(150, STANDALONE), (0, None))

    def test_a_session_over_by_itself_reads_as_before(self):
        code, reasons = self.reasons(211, "Walk after dinner")
        self.assertEqual(code, 1)
        self.assertIn('sessions[0] ("Day 1") takes about 61 min with the warm-up: Your setup allows 60 min', reasons)


if __name__ == "__main__":
    unittest.main()
