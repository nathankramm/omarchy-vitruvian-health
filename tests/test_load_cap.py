"""A doctor's load cap rules (round 25, review #4): a cap stated in Limits ("no lifting over 20 lb", "nothing heavier
than 10 kg") replaces the heaviest listed weight in every progression rule, and plan-check refuses a lift whose
lightest load is over it (a 45 lb bar under a 20 lb cap). Before, "at 20 lb, add a rep" was refused, "at 50 lb, add
a rep" passed and so did a barbell bench press."""

import unittest

from test_coach import HOME_GYM, exercise, one_day, ready_home, valid_plan
from vitruvian import plan, plan_gear

DOCTOR = "Doctor said no lifting over 20 lb"


def lifts_line(text):
    return {"lifts": text}


def reasons(b, *exercises, lifts="When every set reaches the top of its range, add 1 rep."):
    return plan.check(valid_plan(b, sessions=one_day(*exercises), progression=lifts_line(lifts)), b)


def mentions(got, words):
    return any(words in r for r in got)


class TheCapIsTheTopTest(unittest.TestCase):
    """Dumbbells 5–50 lb at home, and the doctor's 20 lb."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home(limits=DOCTOR)

    def test_at_the_cap_add_a_rep_passes(self):
        got = reasons(
            self.b,
            exercise(load="the 15 lb dumbbell"),
            lifts="Add 5 lb or the next dumbbell at the top of the range; at 20 lb, add a rep.",
        )
        self.assertEqual(got, [])

    def test_at_the_heaviest_dumbbell_is_past_the_cap(self):
        got = reasons(
            self.b, exercise(), lifts="Add 5 lb or the next dumbbell at the top of the range; at 50 lb, add a rep."
        )
        self.assertTrue(mentions(got, "past the limit in Your setup (20 lb)"), got)

    def test_a_load_step_must_say_what_happens_at_the_cap(self):
        got = reasons(self.b, exercise(), lifts="Add 5 lb or the next dumbbell at the top of the range.")
        self.assertTrue(mentions(got, "say what happens at the limit in Your setup (20 lb)"), got)

    def test_a_45_lb_bar_is_over_the_cap(self):
        got = reasons(self.b, exercise("barbell_bench_press", "Bench press"))
        self.assertTrue(mentions(got, '"Bench press": its lightest load, 45 lb, is above the limit in Your setup'), got)

    def test_dumbbells_from_5_lb_are_not(self):
        self.assertEqual(reasons(self.b, exercise("db_bench_press", "Dumbbell bench press", load="10 lb")), [])

    def test_the_brief_leaves_the_bar_out(self):
        ids = {e["id"] for e in self.b["exercises"]}
        self.assertNotIn("barbell_bench_press", ids)
        self.assertIn("db_bench_press", ids)

    def test_a_stated_load_over_the_cap_stays_refused(self):
        got = reasons(self.b, exercise(load="25 lb"))
        self.assertTrue(mentions(got, "is above the limit in Your setup"), got)


class InKilogramsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home(limits="Nothing heavier than 10 kg until the stitches are out")

    def test_the_cap_reads_in_kilograms(self):
        self.assertAlmostEqual(plan_gear.limit_cap_lb({"limits": "Nothing heavier than 10 kg"}), 22.046, places=2)

    def test_at_10_kg_passes_and_the_bar_does_not(self):
        ok = reasons(
            self.b, exercise(load="8 kg"), lifts="Add the next dumbbell at the top of the range; at 10 kg, add a rep."
        )
        self.assertEqual(ok, [])
        got = reasons(self.b, exercise("barbell_bench_press", "Bench press"))
        self.assertTrue(mentions(got, "its lightest load, 45 lb, is above the limit"), got)


class BellsAndGymsTest(unittest.TestCase):
    def test_the_lightest_bell_over_the_cap_is_refused(self):
        equipment = {**HOME_GYM["equipment"], "kettlebells": {"weights": "35, 53"}}
        _, b = ready_home(limits=DOCTOR, equipment=equipment)
        got = reasons(b, exercise("kb_swing", "Kettlebell swing"))
        self.assertTrue(mentions(got, '"Kettlebell swing": its lightest load, 35 lb, is above the limit'), got)

    def test_a_gym_with_no_weights_listed_takes_the_cap_as_its_top(self):
        _, b = ready_home(
            limits=DOCTOR, where={"kind": "gym", "place": "Gold's Gym, Austin TX"}, equipment={"dumbbells": True}
        )
        ok = reasons(b, exercise(load="15 lb"), lifts="Add 5 lb at the top of the range; at 20 lb, add a rep.")
        self.assertEqual(ok, [])
        past = reasons(b, exercise(), lifts="Add 5 lb at the top of the range; at 30 lb, add a rep.")
        self.assertTrue(mentions(past, "past the limit in Your setup (20 lb)"), past)

    def test_no_cap_no_change(self):
        _, b = ready_home(limits="")
        got = reasons(
            b, exercise(), lifts="Add 5 lb or the next dumbbell at the top of the range; at 50 lb, add a rep."
        )
        self.assertEqual(got, [])


if __name__ == "__main__":
    unittest.main()
