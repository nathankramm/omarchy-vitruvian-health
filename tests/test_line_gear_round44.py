"""Round 44, F2 (R40-C1-7 again): on a dumbbells-only setup, gear named only in an exercise's load, workaround or
bad-weather line ("Use the leg extension instead", "Wear a weighted vest", "Do these on the GHD", "Lie on the decline
bench") stood under "Checked by Vitruvian: each exercise's equipment is in your setup". The names-only gear words and
more gear no setup lists are read in those lines as in a name, and a line that says more than the gear Vitruvian
checks, the body and how the lift is done leaves the equipment part off the line, counted in Not checked (D375's rule).
Every record is synthetic; each case is round 44's (repro/V/f234.py) or its reviewer's (t2.py)."""

import copy
import unittest

import claims
import helpers
from test_coach import HOME_GYM, cardio, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check
from vitruvian import plan, plan_gear, profile

DUMBBELLS = {"dumbbells": {"weights": "5–50"}, "outdoor_route": True}


def brief_home(**setup):
    s = copy.deepcopy(HOME_GYM)
    s.update(limits="", experience={"level": "3+", "note": ""})
    s.update(setup)
    home = coach_home()
    out, code = profile_save(home, s)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return home, read(home, "plan-brief.json")


class GearInAnExercisesLinesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = brief_home(equipment=DUMBBELLS)
        cls.gym, cls.gb = brief_home()

    def test_gear_the_setup_lacks_in_a_load_or_workaround_line_is_refused(self):
        rows = [
            exercise("db_goblet_squat", "Goblet squat", load="35 lb", workaround="Use the leg extension instead"),
            exercise("push_up", "Push-up", load="Wear a weighted vest"),
            exercise("db_rdl", "Dumbbell Romanian deadlift", load="35 lb", workaround="Do these on the GHD"),
            exercise("db_floor_press", "Dumbbell floor press", load="35 lb", workaround="Lie on the decline bench"),
            exercise("push_up", "Push-up", load="Hands in the rings"),
            exercise("db_curl", "Dumbbell curl", load="20 lb", workaround="Arms on the preacher bench"),
            exercise("push_up", "Push-up", load="Hands on the ab wheel"),
            exercise("db_goblet_squat", "Dumbbell goblet squat", load="35 lb", workaround="Feet on a stability ball"),
        ]  # fmt: skip
        for ex in rows:
            with self.subTest(line=ex.get("workaround") or ex.get("load")):
                out, code = _check(self.home, valid_plan(self.b, sessions=one_day(ex)))
                self.assertNotEqual(code, 0, out)

    def test_on_the_home_gym_too(self):
        rows = [
            exercise("barbell_row", "Barbell row", load="Bar in the landmine"),
            exercise("barbell_back_squat", "Barbell back squat", load="Bar with chains"),
            exercise("barbell_back_squat", "Barbell back squat", workaround="Use the safety squat bar"),
            exercise("db_bench_press", "Dumbbell bench press", workaround="Set the bench to a steep incline"),
            exercise("db_curl", "Dumbbell curl", load="Use the EZ bar instead"),
        ]
        for ex in rows:
            with self.subTest(line=ex.get("workaround") or ex.get("load")):
                out, code = _check(self.gym, valid_plan(self.gb, sessions=one_day(ex)))
                self.assertNotEqual(code, 0, out)

    def test_a_line_on_its_own_gear_or_a_hill_passes(self):
        rows = [
            cardio(
                "outdoor_walk", "Outdoor walk", workaround="Find a steep incline", bad_weather="Dumbbell goblet squat"
            ),
            exercise("db_goblet_squat", "Dumbbell goblet squat", load="35 lb"),
            exercise(
                "db_goblet_squat", "Dumbbell goblet squat", load="35 lb", workaround="Hold one dumbbell at the chest"
            ),
        ]
        for ex in rows:
            with self.subTest(line=ex.get("workaround") or ex.get("load")):
                out, code = _check(self.home, valid_plan(self.b, sessions=one_day(ex)))
                self.assertEqual(code, 0, out)


class TheEquipmentClaimNarrowsTest(unittest.TestCase):
    """No list reads every gear's name, so a line that says more than gear Vitruvian checks, the body and how the lift
    is done leaves the equipment part off the Checked line, and Not checked counts those lines (D375's rule)."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = brief_home(equipment=DUMBBELLS)

    def test_a_line_naming_gear_no_list_holds_leaves_the_claim_off(self):
        ex = exercise("db_goblet_squat", "Goblet squat", load="35 lb", workaround="Use the Hammer Strength unit")
        out, code = _check(self.home, valid_plan(self.b, sessions=one_day(ex)))
        self.assertEqual(code, 0, out)
        self.assertNotIn(plan.EQUIPMENT_CLAIM, out["checked"])
        self.assertIn("the equipment 1 exercise line adds", out["not_checked"])
        # Vitruvian's own lines then claim nothing past what is true (D375)
        self.assertEqual(claims.problems([out["checked"], out["not_checked"]], plan.CHECKED_LINES), [])

    def test_a_line_read_whole_keeps_it(self):
        ex = exercise("db_goblet_squat", "Goblet squat", load="35 lb", workaround="Hold one dumbbell at the chest")
        out, code = _check(self.home, valid_plan(self.b, sessions=one_day(ex)))
        self.assertEqual(code, 0, out)
        self.assertIn(plan.EQUIPMENT_CLAIM, out["checked"])

    def test_a_gear_phrases_word_alone_is_read_only_as_gear_the_setup_has(self):
        # the reviewer's "load box" (t2.py): "squat to a box" stood under the claim with no box in the setup
        gym, gb = brief_home()
        ex = exercise("db_goblet_squat", "Goblet squat", load="35 lb, squat to a box")
        out, code = _check(gym, valid_plan(gb, sessions=one_day(ex)))
        self.assertEqual(code, 0, out)
        self.assertNotIn(plan.EQUIPMENT_CLAIM, out["checked"])
        # a bench on dumbbells alone says more than the setup; on the home gym's flat bench it is the setup's
        row = exercise("db_one_arm_row", "Dumbbell one-arm row", load="35 lb", workaround="one knee on the bench")
        out, code = _check(self.home, valid_plan(self.b, sessions=one_day(row)))
        self.assertEqual(code, 0, out)
        self.assertNotIn(plan.EQUIPMENT_CLAIM, out["checked"])
        out, code = _check(gym, valid_plan(gb, sessions=one_day(row)))
        self.assertEqual(code, 0, out)
        self.assertIn(plan.EQUIPMENT_CLAIM, out["checked"])

    def test_a_word_of_many_gears_is_read_only_as_the_exercises_own(self):
        # "bar" may be a barbell, a trap bar or a pull-up bar: on a dumbbell lift it says more, though the gym has a bar
        gym, gb = brief_home()
        ex = exercise("db_goblet_squat", "Goblet squat", load="35 lb", workaround="hold the bar across the back")
        out, code = _check(gym, valid_plan(gb, sessions=one_day(ex)))
        self.assertEqual(code, 0, out)
        self.assertNotIn(plan.EQUIPMENT_CLAIM, out["checked"])

    def test_a_gear_phrase_the_setup_has_is_read_whole(self):
        home, b = brief_home(equipment={**DUMBBELLS, "plyo_box": True})
        ex = exercise("db_goblet_squat", "Goblet squat", load="35 lb", workaround="sit back to the plyo box")
        out, code = _check(home, valid_plan(b, sessions=one_day(ex)))
        self.assertEqual(code, 0, out)
        self.assertIn(plan.EQUIPMENT_CLAIM, out["checked"])

    def test_an_angle_or_a_measure_is_how_the_lift_is_done(self):
        # the bench's P1 (round 45): its push-up workaround left the claim off for "degrees"
        for line in ["hands under the shoulder line, elbows about 45 degrees from the ribs",
                     "look straight ahead, elbows tucked, spares the shoulder"]:  # fmt: skip
            ex = exercise("push_up", "Push-up", workaround=line)
            self.assertTrue(plan_gear.line_read_whole(line, ex, profile.exercises()), line)


if __name__ == "__main__":
    unittest.main()
