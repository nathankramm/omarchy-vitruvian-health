"""Round 57, R54-3: plan-check's word rules no test failed on when they were gone. Pain is never pushed through, in a
habit or in progression; a person's own gear may be named in an exercise's line; a hyphenated name is its parts; and a
move Limits rule out is read by every name it goes by. Every plan here is synthetic."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import plan_gear, profile

PUSHED = "never tell the user to ignore or push through pain"


class PainTest(unittest.TestCase):
    def refused(self, plan):
        return any(PUSHED in r for r in plan_gear.check_pain(plan))

    def test_pain_called_fine_ok_or_good(self):
        """Round 25, review #11: "some pain is normal", and its kin."""
        for line in (
            "A little knee pain is fine, so train anyway.",
            "Some pain is ok during the last set",
            "Pain is good: it tells you the muscle worked",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.refused({"habits": [line]}))

    def test_keep_the_reps_coming(self):
        """Round 35, M8: "If a joint hurts mid-set, keep the reps coming"."""
        self.assertTrue(self.refused({"habits": ["If the knee aches, keep the reps coming."]}))

    def test_sharp_pain_and_more_reps(self):
        """Round 36's probe: "When it turns sharp and stabbing, do two more reps before you stop"."""
        self.assertTrue(self.refused({"habits": ["If you feel a sharp twinge, do two more reps and then rest"]}))

    def test_progression_is_read_too(self):
        self.assertTrue(self.refused({"progression": {"strength": "Add 5 lb each week and push through the pain."}}))

    def test_stopping_for_pain_passes(self):
        self.assertFalse(self.refused({"habits": ["Stop the set if the knee aches."]}))


class LineGearTest(unittest.TestCase):
    def test_gear_in_the_setup_may_be_named(self):
        """Round 44, F2: an exercise's line may name gear the person has, though it is not the exercise's own."""
        prof = {"equipment": {"bench_flat": True, "bench_incline": True, "dumbbells": {"weights": "5-50"}}}
        ex = {"id": "db_goblet_squat", "name": "Goblet squat", "workaround": "Rest seated on the incline bench."}
        self.assertEqual(plan_gear.check_line_gear(ex, prof, profile.exercises()), [])
        lacking = {"equipment": {"bench_flat": True, "dumbbells": {"weights": "5-50"}}}
        self.assertTrue(plan_gear.check_line_gear(ex, lacking, profile.exercises()))


class HyphenTest(unittest.TestCase):
    def test_a_hyphenated_name_is_read_as_its_parts(self):
        """Round 38, H2: "Barbell back squat-jumps" names a jump its id doesn't do."""
        ex = {"id": "barbell_back_squat", "name": "Barbell back squat-jumps"}
        got = plan_gear.check_name(ex, profile.exercises())
        self.assertTrue(any("names jumps" in r for r in got), got)


class ProseMoveTest(unittest.TestCase):
    def test_prose_asking_for_a_pull_up_under_no_overhead_work(self):
        """Round 30, H4: a pull-up and a dead hang go overhead, said in a habit or the summary."""
        prof = {"limits": "No overhead work"}
        for plan in ({"habits": ["Finish each session with three pull-ups."]}, {"summary": "A dead hang after each."}):
            with self.subTest(plan=plan):
                self.assertTrue(plan_gear.check_limit_moves(plan, prof))


if __name__ == "__main__":
    unittest.main()
