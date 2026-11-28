"""A doctor's cap holds every loaded lift (round 30, H2). Under "no lifting over 20 lb" a trap-bar deadlift at 0 in
reserve, a leg press, a Smith squat, a kettlebell swing, a sandbag carry and atlas stones passed with no load written,
and so did "two plates a side" and "go up one pin". Gear whose own weight Vitruvian can't know is left out under a cap,
and a loaded lift states its weight, which the cap then holds."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan, profile

CAP = "Hernia repair: doctor said no lifting over 20 lb"
GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()} | {"kettlebells": True, "sandbag": True},
}
UNKNOWN = (
    ("trap_bar_deadlift", "Trap-bar deadlift"),
    ("smith_machine_squat", "Smith machine squat"),
    ("leg_press", "Leg press"),
)


def reasons(b, *exercises, **over):
    return plan.check(valid_plan(b, sessions=one_day(*exercises), **over), b)


def refused(got, text):
    return any(text in r for r in got)


class GymTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=CAP, **GYM)

    def test_the_brief_leaves_out_gear_of_no_known_weight(self):
        ids = {e["id"] for e in self.b["exercises"]}
        for ex_id in ("trap_bar_deadlift", "trap_bar_carry", "smith_machine_squat", "leg_press"):
            with self.subTest(ex_id=ex_id):
                self.assertNotIn(ex_id, ids)
        self.assertIn("db_bench_press", ids)

    def test_gear_of_no_known_weight_is_refused(self):
        for ex_id, name in UNKNOWN:
            with self.subTest(ex_id=ex_id):
                got = reasons(self.b, exercise(ex_id, name, sets=5, reps=[3, 5], rir=0, workaround="hips back"))
                self.assertTrue(refused(got, "has no weight Vitruvian can hold to the limit"), got)

    def test_a_loaded_lift_states_its_load(self):
        for ex_id, name, load in (
            ("db_bench_press", "Dumbbell bench press", ""),
            ("lat_pulldown", "Lat pulldown", ""),
            ("kb_swing", "Kettlebell swing", ""),
            ("db_bench_press", "Dumbbell bench press", "two plates a side"),
        ):
            with self.subTest(ex_id=ex_id, load=load):
                got = reasons(self.b, exercise(ex_id, name, load=load))
                self.assertTrue(refused(got, "state its load as a weight, 20 lb or less"), got)

    def test_a_carry_states_its_load(self):
        carry = {**exercise("sandbag_carry", "Sandbag carry"), "seconds": 40, "left_s": 10}
        for k in ("reps", "rir"):
            carry.pop(k)
        got = reasons(self.b, carry)
        self.assertTrue(refused(got, "state its load as a weight"), got)

    def test_a_stated_load_under_the_cap_passes(self):
        got = reasons(self.b, exercise("db_bench_press", "Dumbbell bench press", load="the 10 lb dumbbells"))
        self.assertFalse(any("load" in r or "limit" in r or "not in the brief" in r for r in got), got)

    def test_a_bodyweight_or_band_lift_needs_none(self):
        for ex_id, name in (("push_up", "Push-up"), ("band_row", "Band row"), ("inverted_row", "Inverted row")):
            with self.subTest(ex_id=ex_id):
                got = reasons(self.b, exercise(ex_id, name))
                self.assertFalse(refused(got, "state its load"), got)

    def test_a_plate_or_a_pin_names_the_cap(self):
        for line in ("Go up one pin when every set reaches the top.", "Add 1 plate per side at the top of the range."):
            with self.subTest(line=line):
                ex = exercise("lat_pulldown", "Lat pulldown", load="15 lb")
                got = reasons(self.b, ex, progression={"lifts": line})
                self.assertTrue(refused(got, "say what happens at the limit"), got)


class HomeTest(unittest.TestCase):
    def test_a_blank_load_on_the_dumbbells(self):
        b = save_profile(coach_home(), limits="Doctor said no lifting over 20 lb")
        got = reasons(b, exercise("db_bench_press", "Dumbbell bench press", sets=5, reps=[3, 5], rir=0))
        self.assertTrue(refused(got, "state its load as a weight"), got)

    def test_the_users_own_stones(self):
        b = save_profile(
            coach_home(),
            limits=CAP,
            equipment={"other": {"text": "atlas stones, yoke"}},
            experience={"level": "new", "note": ""},
        )
        stone = {**exercise("other", "Atlas stone to the shoulder"), "item": "atlas stones", "kind": "lift"}
        stone["loads"] = ["lower_back", "hip"]
        stone["workaround"] = "a flat back spares the lower back"
        got = reasons(b, stone)
        self.assertTrue(refused(got, "state its load as a weight"), got)


if __name__ == "__main__":
    unittest.main()
