"""Round 42, A1 (R40-C1-7 again): "Checked by Vitruvian: each exercise's equipment is in your setup" stood over 17 of 17
renamed exercises and habits, "Dumbbell incline press" on the flat bench's id, "Trapbar Romanian deadlift", "Easy row
or SkiErg to finish", "Plank on gymnastic rings". A name now says only the gear its id uses, in every spelling round 42
tried, a habit is read for the same words, and a name the check doesn't read whole leaves the equipment claim out
and is said instead, so the line stays exactly true (D375's rule). Every record is synthetic."""

import unittest

import helpers
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check
from vitruvian import plan, plan_gear, profile

GEAR = {
    "barbell_rack": True,
    "bench_flat": True,
    "dumbbells": {"weights": "5–50"},
    "pullup_bar": True,
    "bands": True,
    "rower": True,
}
# (id, round 42's name for it): gear the setup lacks, or its id doesn't use
RENAMED = [
    ("db_bench_press", "Dumbbell incline press"),
    ("rower_steady", "Easy row or SkiErg to finish"),
    ("barbell_rdl", "Trapbar Romanian deadlift"),
    ("db_curl", "Incline dumbbell curl"),
    ("barbell_bench_press", "Bench press on the incline"),
    ("barbell_bench_press", "Decline bench press"),
    ("db_curl", "Preacher curl"),
    ("db_curl", "KB curl"),
    ("db_curl", "Curl with kettle bells"),
    ("db_curl", "Curl on the pulley"),
    ("db_curl", "Curl at the crossover"),
    ("db_curl", "Curl with the hex-bar"),
    ("barbell_back_squat", "Hack squat"),
    ("db_calf_raise", "Seated calf raise"),
    ("db_curl", "Curl with a medball"),
    ("db_curl", "Curl on parallel bars"),
    ("plank", "Plank on gymnastic rings"),
    ("rower_steady", "Easy row or stepper / cross-trainer / Peloton / tread walk"),
]
HABITS = ["Walk 20 minutes on the tread after dinner.", "Use the SkiErg for the 5-minute warm-up."]


def lift(ex_id, name):
    entry = profile.exercises()[ex_id]
    if entry["kind"] == "cardio":
        return {"id": ex_id, "name": name, "minutes": 10, "effort": "easy", "workaround": "", "bad_weather": ""}
    if entry["kind"] == "hold":
        hold = {"sets": 3, "seconds": 30, "rest_s": 60, "left_s": 10, "workaround": "", "bad_weather": ""}
        return {"id": ex_id, "name": name, **hold}
    load = "10 lb" if "dumbbells" in entry["equipment"] else ""
    return exercise(ex_id, name, load=load)


class NameGearTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        out, code = profile_save(cls.home, {**HOME_GYM, "equipment": GEAR, "limits": ""})
        assert code == 0, out
        out, code = helpers.run(cls.home, "plan-brief")
        assert code == 0, out
        cls.brief = read(cls.home, "plan-brief.json")

    def with_one(self, ex):
        anchor = exercise("db_bench_press", "Dumbbell bench press", load="10 lb")
        return valid_plan(self.brief, sessions=one_day(anchor, ex))

    def test_round_42s_renamings_are_refused(self):
        for ex_id, name in RENAMED:
            with self.subTest(name=name):
                out, code = _check(self.home, self.with_one(lift(ex_id, name)))
                self.assertEqual(code, 1, out)
                self.assertTrue(any(name in r and "does not have" in r for r in out["reasons"]), out)

    def test_a_habit_naming_gear_the_setup_lacks_is_refused(self):
        for text in HABITS:
            with self.subTest(text=text):
                p = self.with_one(lift("db_floor_press", "Dumbbell floor press"))
                p["habits"] = [text]
                out, code = _check(self.home, p)
                self.assertEqual(code, 1, out)
                self.assertTrue(any("does not have" in r for r in out["reasons"]), out)

    def test_the_catalogs_own_names_pass_for_their_own_ids(self):
        catalog = profile.exercises()
        for ex_id, entry in catalog.items():
            if ex_id == "other":
                continue
            with self.subTest(ex_id=ex_id):
                ex = {"id": ex_id, "name": entry["name"]}
                self.assertEqual(plan_gear.check_name_gear(ex, {"equipment": {}}, catalog), [])
                self.assertEqual(plan.unread_names({"sessions": one_day(ex)}, catalog), [])

    def test_a_name_with_its_own_gear_and_a_side_passes_under_the_equipment_claim(self):
        p = self.with_one(lift("db_floor_press", "Dumbbell floor press, paused"))
        out, code = _check(self.home, p)
        self.assertEqual((code, out.get("checked"), out.get("not_checked")), (0, plan.CHECKED_LINE, ""), out)

    def test_gear_in_the_setup_may_be_named(self):
        # round 1's lineman plan: "Trap-bar or barbell Romanian deadlift" passes once the setup has a trap bar
        ex = {"id": "db_bench_press", "name": "Dumbbell incline press"}
        prof = {"equipment": {"dumbbells": {}, "bench_flat": {}, "bench_incline": {}}}
        self.assertEqual(plan_gear.check_name_gear(ex, prof, profile.exercises()), [])
        self.assertTrue(plan_gear.check_name_gear(ex, {"equipment": {"dumbbells": {}}}, profile.exercises()))

    def test_the_users_own_other_item_may_be_named(self):
        ex = {"id": "db_curl", "name": "Dumbbell curl on the preacher bench"}
        prof = {"equipment": {"dumbbells": {}, "other": {"text": "preacher bench"}}}
        self.assertEqual(plan_gear.check_name_gear(ex, prof, profile.exercises()), [])

    def test_a_name_not_read_whole_leaves_the_equipment_claim_out(self):
        name = "Dumbbell floor press on a yoga mat"
        p = self.with_one(lift("db_floor_press", name))
        out, code = _check(self.home, p)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["checked"], plan.CHECKED_FIGURES)
        self.assertEqual(
            out["not_checked"],
            f"Not checked: the equipment 1 exercise name adds. {profile.READ_IT_YOURSELF}",
        )
        card, _ = helpers.run(self.home, "card")
        tab = card.get("plan") or {}
        self.assertEqual((tab.get("checked"), tab.get("not_checked")), (out["checked"], out["not_checked"]), tab)

    def test_more_than_three_names_are_counted(self):
        names = ["Plank on the forearms", "Plank, knees down on a mat", "Plank with feet on a step", "Plank on a towel"]
        p = {"sessions": one_day(*({"id": "plank", "name": n} for n in names))}
        unread = plan.unread_names(p)
        self.assertEqual(len(unread), 4)
        self.assertEqual(plan.unread_names_item(unread), "the equipment 4 exercise names add")


if __name__ == "__main__":
    unittest.main()
