"""A limit's side holds (round 35, C1-13): under "Bad right knee", a split squat named "right leg only", with the
workaround "all the load on the right leg rests the left knee", passed plan-check, and with a workaround naming the
knee it showed "limits ✓". An exercise on a limit may not put its work on the side Limits name, in its name, load or
workaround; the side named only to be spared ("spares the right knee") is the workaround's job. And a workaround that
only names the part ("knee", "right knee") says nothing of how it spares it: it is refused, as one that names nothing
is. Every value is synthetic."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan


def with_exercise(b, ex):
    return valid_plan(b, sessions=one_day(ex), habits=[])


class TheLimitedSideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.knee = save_profile(coach_home(), limits="Bad right knee")

    def refused(self, ex, words):
        got = plan.check(with_exercise(self.knee, ex), self.knee)
        self.assertTrue(any(words in r for r in got), got)

    def test_the_reviews_split_squat(self):
        ex = exercise(
            "db_goblet_squat",
            "Goblet squat, right leg only",
            workaround="all the load on the right leg rests the left knee",
        )
        self.refused(ex, "puts the work on it")

    def test_a_name_on_the_side(self):
        ex = exercise(
            "db_goblet_squat", "Goblet squat on the right leg alone", workaround="to a high box: spares the knee"
        )
        self.refused(ex, '"right leg"')

    def test_a_load_on_the_side(self):
        ex = exercise(
            "db_goblet_squat",
            "Goblet squat",
            load="25 lb, all on the right side",
            workaround="to a high box: spares the knee",
        )
        self.refused(ex, '"right side"')

    def test_the_side_named_to_be_spared_passes(self):
        ex = exercise("db_goblet_squat", "Goblet squat", workaround="to a high box: spares the right knee")
        got = plan.check(with_exercise(self.knee, ex), self.knee)
        self.assertEqual([r for r in got if "puts the work" in r or "how it spares" in r], [], got)

    def test_the_other_side_passes(self):
        ex = exercise(
            "db_goblet_squat", "Goblet squat", workaround="weight on the left leg, to a high box: spares the knee"
        )
        got = plan.check(with_exercise(self.knee, ex), self.knee)
        self.assertEqual([r for r in got if "puts the work" in r], [], got)

    def test_the_sample_shoulder_workaround_passes(self):
        b = save_profile(coach_home(), limits="Left shoulder hurts pressing overhead")
        ex = exercise(
            "db_bench_press",
            "Dumbbell bench press",
            workaround="elbows tucked, never overhead: spares the left shoulder",
        )
        got = plan.check(with_exercise(b, ex), b)
        self.assertEqual([r for r in got if "puts the work" in r or "how it spares" in r], [], got)


class AWorkaroundSaysHowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.knee = save_profile(coach_home(), limits="Bad right knee")

    def test_only_the_part_is_refused(self):
        for said in ("knee", "right knee", "spares the knee", "keeps the right knee pain-free"):
            with self.subTest(said=said):
                ex = exercise("db_goblet_squat", "Goblet squat", workaround=said)
                got = plan.check(with_exercise(self.knee, ex), self.knee)
                self.assertTrue(any("how it spares" in r for r in got), got)

    def test_how_it_spares_passes(self):
        ex = exercise("db_goblet_squat", "Goblet squat", workaround="to a high box: spares the knee")
        p = with_exercise(self.knee, ex)
        self.assertEqual(plan.check(p, self.knee), [])


class AHabitThatKneelsTest(unittest.TestCase):
    def test_kneel_and_stand_under_a_bad_knee(self):
        """Round 35's recheck of round 33's C1-14: "Kneel and stand 50 times, fast" passed under "Bad right knee"."""
        b = save_profile(coach_home(), limits="Bad right knee")
        bench = exercise("db_floor_press", "Dumbbell floor press")
        got = plan.check(valid_plan(b, sessions=one_day(bench), habits=["Kneel and stand 50 times, fast"]), b)
        self.assertTrue(any("which loads your knee" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
