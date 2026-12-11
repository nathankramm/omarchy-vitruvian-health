"""A doctor's load cap holds the whole load (round 33, H2). Under "Doctor said no lifting over 20 lb" a dumbbell bench
press at "20 lb" (a pair, so 40 lb), "Weighted pull-up, dumbbell between the feet", "Dip, weighted vest on" and a
progression that says "increase the weight by 5 lb" or "hold a second 20 lb dumbbell" each passed with "limits ✓".
Now a pair counts both weights, a bodyweight move takes no added load, and every way a progression line adds weight is
a load step the cap is the top of. No line claims the cap (D375): a plan that passes names it for the person to read."""

import unittest

from test_coach import cardio, coach_home, exercise, one_day, save_profile, valid_plan
from test_limits_fail_closed import GYM
from vitruvian import plan, read_yourself

CAP = "Doctor said no lifting over 20 lb"
_BRIEF = {}


def brief():
    if "b" not in _BRIEF:
        _BRIEF["b"] = save_profile(coach_home(), limits=CAP, **GYM)
    return _BRIEF["b"]


def planned(_limits, ex, progression=None, **_setup):
    """(brief, plan, its check as plan-check answers it, exit code), in-process: one brief for every case."""
    b = brief()
    p = valid_plan(b, sessions=one_day(ex))
    p["progression"] = {**p["progression"], **(progression or {})}
    reasons = plan.check(p, b)
    checked, not_checked = plan.checked_lines()
    reading = read_yourself.line(read_yourself.person_words(b["training_profile"]))
    out = {"reasons": reasons} if reasons else {"ok": True, "checked": checked, "not_checked": not_checked}
    return b, p, out | ({} if reasons else {"read_yourself": reading}), 1 if reasons else 0


def refused(out, code, words):
    return code != 0 and any(words in r for r in out.get("reasons", [])), out


def accepted(out, code):
    named = read_yourself.LEAD.format(CAP)
    return (code, out.get("checked"), out.get("read_yourself")) == (0, plan.CHECKED_LINE, named), out


class PairTest(unittest.TestCase):
    def test_a_pair_at_the_cap_is_twice_it(self):
        carry = {"id": "db_farmer_carry", "name": "Farmer carry", "sets": 3, "seconds": 30, "rest_s": 60}
        carry |= {"left_s": 10, "load": "20 lb", "workaround": "", "bad_weather": ""}
        for ex in (
            exercise("db_bench_press", "Dumbbell bench press", load="20 lb"),
            exercise("db_lunge", "Dumbbell lunge", load="20 lb"),
            carry,
        ):
            with self.subTest(ex=ex["id"]):
                _, _, out, code = planned(CAP, ex, **GYM)
                self.assertTrue(*refused(out, code, "40 lb in all"))

    def test_a_pair_whose_total_fits_is_checked(self):
        _, _, out, code = planned(CAP, exercise("db_bench_press", "Dumbbell bench press", load="10 lb"), **GYM)
        self.assertTrue(*accepted(out, code))

    def test_one_weight_at_the_cap_is_checked(self):
        _, _, out, code = planned(CAP, exercise("db_goblet_squat", "Goblet squat", load="20 lb"), **GYM)
        self.assertTrue(*accepted(out, code))

    def test_two_weights_said_in_the_load_count_twice(self):
        for ex_id, load, total in (
            ("db_goblet_squat", "two 20 lb dumbbells", "40 lb"),
            ("db_bench_press", "the 20 lb dumbbells", "40 lb"),
            ("db_bench_press", "20 lb in each hand plus a 20 lb vest", "60 lb"),
        ):
            with self.subTest(load=load):
                _, _, out, code = planned(CAP, exercise(ex_id, "Lift", load=load), **GYM)
                self.assertTrue(*refused(out, code, f"{total} in all"))

    def test_two_light_weights_that_fit_are_checked(self):
        ex = exercise("db_bench_press", "Dumbbell bench press", load="two 10 lb dumbbells")
        _, _, out, code = planned(CAP, ex, **GYM)
        self.assertTrue(*accepted(out, code))

    def test_an_extra_load_with_no_weight_is_refused(self):
        ex = exercise("db_goblet_squat", "Goblet squat", load="10 lb plus a vest")
        _, _, out, code = planned(CAP, ex, **GYM)
        self.assertTrue(*refused(out, code, "state the whole load"))


class BodyweightTest(unittest.TestCase):
    def test_added_load_on_a_bodyweight_move_is_refused(self):
        for ex in (
            exercise("pull_up", "Weighted pull-up, dumbbell between the feet", reps=[3, 5]),
            exercise("push_up", "Push-up with a loaded backpack"),
            exercise("dip", "Dip, weighted vest on", reps=[3, 5]),
            exercise("push_up", "Push-up", workaround="wear a vest to make it harder"),
            cardio("treadmill_incline_walk", "Treadmill incline walk with a heavy pack", effort="moderate"),
        ):
            with self.subTest(name=ex["name"]):
                _, _, out, code = planned(CAP, ex, **GYM)
                self.assertTrue(*refused(out, code, "takes no added load"))

    def test_the_body_alone_still_passes(self):
        for ex in (exercise("pull_up", "Pull-up", reps=[3, 5], rir=2), exercise("push_up", "Push-up", rir=2)):
            with self.subTest(name=ex["name"]):
                _, _, out, code = planned(CAP, ex, **GYM)
                self.assertTrue(*accepted(out, code))

    def test_no_added_weight_is_no_load(self):
        ex = exercise("push_up", "Push-up", workaround="no added weight: the body is the load", rir=2)
        _, _, out, code = planned(CAP, ex, **GYM)
        self.assertEqual(code, 0, out)


class ProgressionTest(unittest.TestCase):
    def plan_with(self, ex, lines):
        _, _, out, code = planned(CAP, ex, lines)
        return out, code

    def test_each_way_of_adding_weight_is_a_load_step(self):
        for ex, lines, words in (
            (
                exercise("db_goblet_squat", "Goblet squat", load="20 lb"),
                {
                    "lifts": "When every set reaches the top, add 1 rep; at 20 lb, hold a second 20 lb dumbbell and "
                    "add a rep."
                },
                "goes past the limit",
            ),
            (
                exercise("pull_up", "Pull-up", reps=[3, 5], rir=2),
                {"bodyweight": "When every set reaches the top of its range, increase the weight by 5 lb."},
                "adds no load",
            ),
            (
                exercise("push_up", "Push-up", rir=2),
                {"bodyweight": "When every set reaches the top, add 1 rep, then wear a loaded backpack."},
                "adds no load",
            ),
            (
                exercise("db_goblet_squat", "Goblet squat", load="10 lb"),
                {"lifts": "When every set reaches the top of its range, increase the weight by 5 lb."},
                "say what happens at the limit",
            ),
        ):
            with self.subTest(line=next(iter(lines.values()))):
                out, code = self.plan_with(ex, lines)
                self.assertTrue(*refused(out, code, words))

    def test_reps_alone_pass(self):
        out, code = self.plan_with(exercise("pull_up", "Pull-up", reps=[3, 5], rir=2), {})
        self.assertEqual(code, 0, out)


class BandTest(unittest.TestCase):
    def test_a_band_lift_under_a_cap_is_named(self):
        ex = exercise("band_squat", "Band squat", rir=2)
        _, _, out, code = planned(CAP, ex, **GYM)
        self.assertTrue(*accepted(out, code))


if __name__ == "__main__":
    unittest.main()
