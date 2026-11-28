"""Every catalog exercise loads each body part that bears its load (round 33, H1). Under "Sore left wrist" a dip, a
pull-up and a dumbbell bench press at 0 in reserve passed with "limits ✓"; so did box jumps and a thruster under a
herniated disc, and sled pushes under plantar fasciitis. The catalog's loads are what plan-check holds a plan to, so
each part must be there: a grip loads the hand, the wrist and the elbow (the forearm's tendons); feet that carry a
load or land from a jump load the ankle and the foot; a jump or a run loads the lower back; a bar on the back loads
the upper back."""

import unittest

from test_coach import cardio, coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan, profile

GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()}
    | {
        k: True
        for k in (
            "kettlebells",
            "medicine_ball",
            "plyo_box",
            "jump_rope",
            "battle_ropes",
            "ski_erg",
            "sled",
            "pool",
            "sandbag",
        )
    },
}

# the review's cases: a Limits phrase, the exercises that passed under it with "limits ✓", the part each loads
REVIEW = (
    ("Sore left wrist", ("dip", "pull_up", "db_bench_press", "kb_swing"), "wrist"),
    ("Sprained thumb", ("barbell_bench_press", "barbell_row", "lat_pulldown", "barbell_curl", "db_curl"), "hand"),
    ("Plantar fasciitis", ("db_farmer_carry", "barbell_lunge", "stair_climber_intervals", "sled_push"), "foot"),
    ("Achilles tendinitis", ("barbell_back_squat", "db_lunge", "plyo_box_step_up", "rower_intervals"), "ankle"),
    ("Torn biceps", ("barbell_deadlift", "kb_swing", "rower_intervals"), "elbow"),
    (
        "Herniated disc L5-S1",
        ("box_jump", "med_ball_thruster", "kb_press", "jump_rope_intervals", "treadmill_run"),
        "lower_back",
    ),
    ("Torn lat", ("barbell_deadlift", "rower_intervals"), "upper_back"),
    ("Torn pec", ("swim",), "chest"),
    ("Torn ACL", ("kb_turkish_getup",), "knee"),
)

# the rules, as the catalog's own groups: equipment held in the hands, or a body held up on them
GRIP_GEAR = {
    "barbell_rack",
    "trap_bar",
    "dumbbells",
    "kettlebells",
    "cable_stack",
    "lat_pulldown",
    "pullup_bar",
    "dip_station",
    "sandbag",
    "medicine_ball",
    "battle_ropes",
    "ski_erg",
    "rower",
    "sled",
    "suspension_trainer",
    "smith_machine",
}
# held up on the hands, or gripping a handle a machine or a band gives
ON_THE_HANDS = {
    "push_up",
    "incline_push_up",
    "bird_dog",
    "machine_chest_press",
    "machine_shoulder_press",
    "machine_row",
    "band_row",
    "band_pull_apart",
    "band_press",
    "band_overhead_press",
    "band_squat",
    "band_good_morning",
    "band_curl",
    "band_pressdown",
    "band_face_pull",
    "band_lateral_raise",
    "band_lat_pull",
    "jump_rope_steady",
    "jump_rope_intervals",
}
# gear whose grip is no load: a leg press's or a machine's side handles, a leg on a pad
NO_GRIP = {
    "leg_press",
    "leg_extension",
    "leg_curl",
    "machine_calf_raise",
    "hip_abduction",
    "back_extension",
    "barbell_hip_thrust",
    "smith_machine_hip_thrust",
    "db_hip_thrust",
}
# a pad on the shin or the heel, the feet free: the ankle bears the pad, not the foot
PAD_ON_THE_LEG = {"leg_extension", "leg_curl"}
# on the hands and knees: the knee bears the body, the feet nothing
KNEELING = {"bird_dog"}
# standing with a heavy load the feet carry, though the knees don't bend under it
STANDING_LOADED = {
    "barbell_overhead_press",
    "barbell_row",
    "barbell_curl",
    "db_shoulder_press",
    "kb_press",
    "barbell_rdl",
    "db_rdl",
    "cable_pull_through",
    "band_good_morning",
}
# a jump or a run lands the body's weight through the spine
IMPACT = {
    "box_jump",
    "jump_rope_steady",
    "jump_rope_intervals",
    "treadmill_run",
    "outdoor_run",
    "outdoor_intervals",
}
# a bar on the back of the shoulders
BAR_ON_THE_BACK = {
    "barbell_back_squat",
    "barbell_box_squat",
    "barbell_lunge",
    "barbell_calf_raise",
    "smith_machine_squat",
}


def gripped(ex_id, entry):
    if ex_id in NO_GRIP:
        return False
    return ex_id in ON_THE_HANDS or bool(set(entry["equipment"]) & GRIP_GEAR)


def legs_work(entry):
    """The legs work: every entry that loads the knee but a kneeling one. Its feet push the floor, a pedal, a platform
    or a footplate."""
    return "knee" in entry["loads"] and entry["id"] not in KNEELING


class RuleTest(unittest.TestCase):
    def test_a_grip_loads_the_hand_wrist_and_elbow(self):
        for ex_id, entry in profile.exercises().items():
            if gripped(ex_id, entry):
                with self.subTest(ex_id=ex_id):
                    self.assertLessEqual({"hand", "wrist", "elbow"}, set(entry["loads"]))

    def test_a_heavy_load_stood_under_loads_the_ankle_and_foot(self):
        catalog = profile.exercises()
        for ex_id in STANDING_LOADED:
            with self.subTest(ex_id=ex_id):
                self.assertLessEqual({"ankle", "foot"}, set(catalog[ex_id]["loads"]))

    def test_where_the_legs_work_the_ankle_and_foot_are_loaded(self):
        for ex_id, entry in profile.exercises().items():
            if legs_work(entry):
                with self.subTest(ex_id=ex_id):
                    want = {"ankle"} if ex_id in PAD_ON_THE_LEG else {"ankle", "foot"}
                    self.assertLessEqual(want, set(entry["loads"]))

    def test_a_jump_or_a_run_loads_the_legs_and_the_lower_back(self):
        catalog = profile.exercises()
        for ex_id in IMPACT:
            with self.subTest(ex_id=ex_id):
                self.assertLessEqual({"knee", "hip", "ankle", "foot", "lower_back"}, set(catalog[ex_id]["loads"]))

    def test_a_bar_on_the_back_loads_the_upper_back(self):
        catalog = profile.exercises()
        for ex_id in BAR_ON_THE_BACK:
            with self.subTest(ex_id=ex_id):
                self.assertIn("upper_back", catalog[ex_id]["loads"])

    def test_the_reviews_cases_load_their_part(self):
        catalog = profile.exercises()
        for _limits, ids, part in REVIEW:
            for ex_id in ids:
                with self.subTest(ex_id=ex_id, part=part):
                    self.assertIn(part, catalog[ex_id]["loads"])


def any_of(kind, ex_id):
    """A dose of the catalog's kind for an id, at the review's 0 in reserve or a hard interval."""
    if kind == "cardio":
        return cardio(ex_id, ex_id.replace("_", " ").capitalize(), minutes=10, effort="moderate")
    if kind == "hold":
        return {
            "id": ex_id,
            "name": ex_id.replace("_", " ").capitalize(),
            "sets": 3,
            "seconds": 30,
            "rest_s": 60,
            "left_s": 1,
            "workaround": "",
            "bad_weather": "",
        }
    return exercise(ex_id, ex_id.replace("_", " ").capitalize(), rir=0)


class ReviewTest(unittest.TestCase):
    def test_each_needs_a_workaround_under_its_limit(self):
        catalog = profile.exercises()
        for limits, ids, part in REVIEW:
            b = save_profile(coach_home(), limits=limits, **GYM)
            by_id = {e["id"]: e for e in b["exercises"]}
            for ex_id in ids:
                with self.subTest(limits=limits, ex_id=ex_id):
                    if ex_id in by_id:
                        self.assertIn(part, by_id[ex_id]["loads_limit"])
                    ex = any_of(catalog[ex_id]["kind"], ex_id)
                    got = plan.check(valid_plan(b, sessions=one_day(ex)), b)
                    self.assertTrue(any("loads a limit in Your setup" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
