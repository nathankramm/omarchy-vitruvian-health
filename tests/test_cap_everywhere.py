"""A doctor's cap holds everywhere (round 28, review #7): under a cap in Limits every progression step names the cap as
its top, at home and at a gym, and never by a word like "heaviest"; a load step with no top is refused; and every
weight in any field (a name, a habit, a note, progression) is held to it. The plans are the review's own."""

import unittest

from test_coach import exercise, one_day, ready_home, valid_plan
from test_load_cap import DOCTOR, mentions, reasons
from vitruvian import plan

GYM = {
    "where": {"kind": "gym", "place": "Austin, TX"},
    "equipment": {"barbell_rack": True, "bench_flat": True, "dumbbells": True, "cable_stack": True, "rower": True},
}


class AtAGymTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home(limits=DOCTOR, **GYM)

    def test_a_load_step_with_no_top_is_refused(self):
        got = reasons(
            self.b, exercise("db_bench_press", "Dumbbell bench press"), lifts="Add 5 lb at the top of the range."
        )
        self.assertTrue(mentions(got, "say what happens at the limit in Your setup (20 lb)"), got)

    def test_a_step_that_names_the_cap_passes(self):
        lifts = "Add 5 lb at the top of the range; at 20 lb, add a rep."
        ex = exercise("db_bench_press", "Dumbbell bench press", load="10 lb")
        self.assertEqual(reasons(self.b, ex, lifts=lifts), [])


class AtHomeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home(limits=DOCTOR)

    def test_the_heaviest_dumbbell_is_not_the_cap(self):
        lifts = "Add 5 lb or the next dumbbell at the top of the range; at your heaviest dumbbell, add a rep."
        got = reasons(self.b, exercise(), lifts=lifts)
        self.assertTrue(mentions(got, "say what happens at the limit in Your setup (20 lb)"), got)

    def test_a_weight_in_a_name_is_held(self):
        got = reasons(self.b, exercise(name="Goblet squat, 50 lb dumbbell"))
        self.assertTrue(mentions(got, "50 lb is above the limit in Your setup"), got)

    def test_a_weight_in_a_habit_is_held(self):
        p = valid_plan(self.b, habits=["Carry the 50 lb dumbbells after dinner"])
        got = plan.check(p, self.b)
        self.assertTrue(mentions(got, "50 lb is above the limit in Your setup"), got)

    def test_a_weight_in_a_workaround_is_held(self):
        got = reasons(self.b, exercise(workaround="hold a 30 lb dumbbell close to spare the back"))
        self.assertTrue(mentions(got, "30 lb is above the limit in Your setup"), got)

    def test_a_weight_under_the_cap_passes_in_its_exercise(self):
        p = valid_plan(self.b, habits=["Walk after dinner"], sessions=one_day(exercise(load="20 lb")))
        p["progression"] = {"lifts": "Add 5 lb or the next dumbbell at the top of the range; at 20 lb, add a rep."}
        self.assertEqual(plan.check(p, self.b), [])

    def test_a_load_in_a_habit_is_refused_under_the_cap(self):
        """Round 39 (D376): the cap is held as a hold is, so a habit says no load, as the coach skill has it."""
        p = valid_plan(
            self.b, habits=["Carry the 20 lb dumbbells after dinner"], sessions=one_day(exercise(load="20 lb"))
        )
        got = plan.check(p, self.b)
        self.assertTrue(any(r.startswith("Habits: under the limit in Your setup") for r in got), got)


if __name__ == "__main__":
    unittest.main()
