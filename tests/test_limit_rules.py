"""limits ✓ only for what is enforced (round 28, review #6): "no <exercise>" is a ban plan-check enforces whatever the
workaround says; "don't", "can't", "max", "limit to" and "no more than" with a weight are caps, every one is read, each
held to the exercises it names; a side is no workaround; and a shoulder limit holds every exercise that loads the
shoulder, floor presses, rows and carries included. The plans are the review's own."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import limit_rules, plan, profile


def brief_for(limits, **setup):
    home = coach_home()
    return save_profile(home, limits=limits, **setup)


def reasons(b, *exercises):
    return plan.check(valid_plan(b, sessions=one_day(*exercises)), b)


class BanTest(unittest.TestCase):
    def test_no_deadlifts_bans_every_deadlift(self):
        b = brief_for("No deadlifts because of my back")
        got = reasons(b, exercise("barbell_deadlift", "Barbell deadlift", workaround="deadlifts with a flat back"))
        self.assertTrue(any("rule out deadlifts" in r for r in got), got)
        got = reasons(b, exercise("db_rdl", "Dumbbell Romanian deadlift", workaround="a flat back spares the back"))
        self.assertTrue(any("rule out deadlifts" in r for r in got), got)

    def test_the_brief_leaves_a_banned_exercise_out(self):
        ids = {e["id"] for e in brief_for("No deadlifts because of my back")["exercises"]}
        self.assertNotIn("barbell_deadlift", ids)
        self.assertIn("db_goblet_squat", ids)

    def test_the_ban_is_checked(self):
        self.assertEqual(profile.limits_split("No deadlifts because of my back"), (["lower back", "deadlifts"], []))
        # round 32: a phrase it reads only in part is not checked, whatever it read
        self.assertEqual(profile.limits_split("No deadlifts on my bad days"), ([], ["No deadlifts on my bad days"]))

    def test_a_cap_on_an_exercise_is_no_ban(self):
        self.assertEqual(limit_rules.bans("No squats over 100 lb"), [])


class CapTest(unittest.TestCase):
    def test_each_way_of_saying_a_cap(self):
        for text in (
            "Lower back surgery: don't lift more than 20 lb",
            "Can't lift more than 20 lb",
            "Limit lifting to 20 lb",
            "20 lb max, doctor's orders",
            "No more than 20 lb",
            "Doctor said no lifting over 20 lb",
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.global_cap(text), 20.0)

    def test_dont_lift_more_than_20_lb_holds_the_dumbbells(self):
        b = brief_for("Lower back surgery: don't lift more than 20 lb")
        got = reasons(b, exercise("db_curl", "Dumbbell curl", load="the 50 lb dumbbells"))
        self.assertTrue(any("50 lb is above the limit" in r for r in got), got)

    def test_every_cap_is_read(self):
        text = "No squats over 100 lb; nothing over 15 lb overhead"
        self.assertEqual(
            [(lb, scope) for lb, scope, _ in limit_rules.caps(text)], [(100.0, ("squats",)), (15.0, ("overhead",))]
        )
        checked, unchecked = profile.limits_split(text)
        self.assertIn("100 lb cap on squats", checked)
        self.assertIn("15 lb cap on overhead", checked)
        self.assertEqual(unchecked, [])

    def test_the_second_cap_holds_the_press(self):
        b = brief_for("No squats over 100 lb; nothing over 15 lb overhead")
        press = exercise("db_shoulder_press", "Dumbbell shoulder press", load="40 lb dumbbells", workaround="")
        got = reasons(b, press)
        self.assertTrue(any("40 lb is above the limit" in r for r in got), got)
        # the squat cap holds only squats: a 40 lb curl is fine
        self.assertFalse(
            any("above the limit" in r for r in reasons(b, exercise("db_curl", "Dumbbell curl", load="40 lb")))
        )


class WorkaroundTest(unittest.TestCase):
    def test_a_side_is_no_workaround(self):
        b = brief_for("Bad right knee")
        got = reasons(b, exercise("barbell_back_squat", "Barbell back squat", workaround="go right to full depth"))
        self.assertTrue(any("the workaround must say what it spares" in r for r in got), got)

    def test_naming_the_knee_still_is(self):
        b = brief_for("Bad right knee")
        ex = exercise("barbell_back_squat", "Barbell back squat", workaround="a box at parallel spares the knee")
        self.assertFalse(any("workaround" in r for r in reasons(b, ex)))


class ShoulderTest(unittest.TestCase):
    """Round 24's still-✓ case: "Torn left rotator cuff" with a floor press, an inverted row and a farmer carry."""

    def test_each_loads_the_shoulder(self):
        catalog = profile.exercises()
        for ex_id in (
            "db_floor_press",
            "barbell_floor_press",
            "inverted_row",
            "db_one_arm_row",
            "barbell_row",
            "cable_row",
            "machine_row",
            "kb_row",
            "band_row",
            "db_chest_supported_row",
            "db_farmer_carry",
            "db_suitcase_carry",
            "kb_carry",
            "trap_bar_carry",
            "sandbag_carry",
        ):
            with self.subTest(ex_id=ex_id):
                self.assertIn("shoulder", catalog[ex_id]["loads"])

    def test_each_needs_a_workaround(self):
        b = brief_for("Torn left rotator cuff")
        for ex_id, name in (("db_floor_press", "Dumbbell floor press"), ("db_one_arm_row", "One-arm dumbbell row")):
            with self.subTest(ex_id=ex_id):
                got = reasons(b, exercise(ex_id, name))
                self.assertTrue(any("loads a limit in Your setup (shoulder)" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
