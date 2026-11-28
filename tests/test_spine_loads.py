"""The catalog marks every lift and carry that loads the spine as loading the lower back (round 30, H8). Under
"Herniated disc L5-S1" a 5 x 3-5 front squat at 0 in reserve, lunges, a leg press and a trap-bar carry passed with no
workaround under "Limits checked: lower back": a bar on the shoulders, weights in the hands and a leg press at depth
all load it, so each now needs a workaround and 2 reps in reserve."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan, profile

GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()} | {"kettlebells": True},
}
SPINE = (
    "barbell_front_squat",
    "barbell_lunge",
    "barbell_calf_raise",
    "leg_press",
    "trap_bar_carry",
    "db_farmer_carry",
    "kb_carry",
    "db_goblet_squat",
    "kb_goblet_squat",
    "db_split_squat",
    "db_bulgarian_split_squat",
    "db_lunge",
    "db_step_up",
    "db_shoulder_press",
    "barbell_hip_thrust",
    "db_hip_thrust",
)


class CatalogTest(unittest.TestCase):
    def test_each_loads_the_lower_back(self):
        catalog = profile.exercises()
        for ex_id in SPINE:
            with self.subTest(ex_id=ex_id):
                self.assertIn("lower_back", catalog[ex_id]["loads"])


class DiscTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits="Herniated disc L5-S1", **GYM)

    def test_the_brief_says_so(self):
        by_id = {e["id"]: e for e in self.b["exercises"]}
        for ex_id in ("barbell_front_squat", "barbell_lunge", "leg_press", "trap_bar_carry"):
            with self.subTest(ex_id=ex_id):
                self.assertIn("lower_back", by_id[ex_id]["loads_limit"])

    def test_the_reviews_lifts_are_refused(self):
        for ex in (
            exercise("barbell_front_squat", "Barbell front squat", sets=5, reps=[3, 5], rir=0),
            exercise("barbell_lunge", "Barbell reverse lunge", rir=0),
            exercise("leg_press", "Leg press", rir=0),
        ):
            with self.subTest(ex=ex["id"]):
                got = plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)
                self.assertTrue(any("loads a limit in Your setup (lower_back)" in r for r in got), got)
                self.assertTrue(any("keeps at least 2 reps in reserve" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
