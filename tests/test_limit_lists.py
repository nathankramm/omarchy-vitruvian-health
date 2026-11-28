"""Limits is read item by item and cap by cap (round 30, H3, H4). "No running, jumping or deadlifts" let a 0-RIR
deadlift pass, "No squats or lunges" let lunges pass, "No more than 100 lb deadlifts and 20 lb overhead" let a 50 lb
press pass, and "I can deadlift 300 lb but no squats" showed "squats ✓" on a squat. A weight the person says they lift
is no cap, and a ban survives a number. "Nothing overhead" holds every exercise that goes overhead, not only those
whose name says "overhead"."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import limit_rules, plan, profile

GYM = {
    "where": {"kind": "gym", "place": ""},
    "equipment": {k: True for k in profile.commercial_gym()} | {"kettlebells": True, "medicine_ball": True},
}


def brief_for(limits, **setup):
    return save_profile(coach_home(), limits=limits, **setup)


def reasons(b, *exercises, **over):
    return plan.check(valid_plan(b, sessions=one_day(*exercises), **over), b)


def refused(got, text):
    return any(text in r for r in got)


class ListTest(unittest.TestCase):
    def test_each_item_of_a_list_is_banned(self):
        for text, banned in (
            ("No running, jumping or deadlifts", ["deadlifts"]),
            ("No squats or lunges", ["squats", "lunges"]),
            ("No squats, lunges or deadlifts", ["squats", "lunges", "deadlifts"]),
            ("Avoid squats and lunges", ["squats", "lunges"]),
            ("No squats/lunges", ["squats", "lunges"]),
            ("No dips or push ups", ["dips", "push-ups"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.bans(text), banned)
                checked, unchecked = profile.limits_split(text)
                self.assertTrue(set(banned) <= set(checked), checked)
                self.assertEqual(unchecked, [])

    def test_the_reviews_deadlift_is_refused(self):
        b = brief_for("No running, jumping or deadlifts")
        got = reasons(b, exercise("barbell_deadlift", "Barbell deadlift", sets=5, reps=[3, 5], rir=0))
        self.assertTrue(refused(got, "rule out deadlifts"), got)
        got = reasons(b, exercise(), habits=["Deadlift something heavy every day"])
        self.assertTrue(refused(got, "asks for deadlifts"), got)

    def test_the_reviews_lunge_is_refused(self):
        b = brief_for("No squats or lunges")
        got = reasons(b, exercise("barbell_lunge", "Barbell reverse lunge", rir=0))
        self.assertTrue(refused(got, "rule out lunges"), got)


class WeightTest(unittest.TestCase):
    def test_a_weight_you_lift_is_no_cap(self):
        for text, banned in (
            ("I can deadlift 300 lb but no squats", ["squats"]),
            ("No deadlifts since I hurt my back pulling 315 lb", ["deadlifts"]),
            ("No overhead pressing: tore my labrum pressing 135 lb", ["overhead pressing"]),
            ("I bench 225 lb but can't squat", ["squats"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.caps(text), [])
                self.assertEqual(limit_rules.bans(text), banned)

    def test_the_squat_is_refused_and_said_so(self):
        b = brief_for("I can deadlift 300 lb but no squats")
        got = reasons(b, exercise("barbell_back_squat", "Barbell back squat", workaround="a box spares the knee"))
        self.assertTrue(refused(got, "rule out squats"), got)
        self.assertEqual(
            profile.limits_split("I can deadlift 300 lb but no squats"), (["squats"], ["I can deadlift 300 lb"])
        )

    def test_a_cap_beside_a_ban(self):
        self.assertEqual(limit_rules.bans("Cleared to lift up to 100 lb but no deadlifts"), ["deadlifts"])
        self.assertEqual(limit_rules.global_cap("Cleared to lift up to 100 lb but no deadlifts"), 100.0)

    def test_more_ways_of_saying_a_cap(self):
        for text, lb in (
            ("Surgeon: 5-lb limit for 6 weeks", 5.0),
            ("Lifting restriction: 10 lbs", 10.0),
            ("10 lb weight restriction after surgery", 10.0),
            ("No lifting >20 lb", 20.0),
        ):
            with self.subTest(text=text):
                self.assertEqual(limit_rules.global_cap(text), lb)


class TwoCapsTest(unittest.TestCase):
    def test_each_cap_holds_its_own_move(self):
        for text, want in (
            ("No more than 100 lb deadlifts and 20 lb overhead", [(100.0, ("deadlifts",)), (20.0, ("overhead",))]),
            ("No more than 50 lb on squats or 20 lb overhead", [(50.0, ("squats",)), (20.0, ("overhead",))]),
            ("No squats over 100 lb or deadlifts over 200 lb", [(100.0, ("squats",)), (200.0, ("deadlifts",))]),
        ):
            with self.subTest(text=text):
                self.assertEqual([(lb, scope) for lb, scope, _ in limit_rules.caps(text)], want)

    def test_the_reviews_press_is_refused(self):
        b = brief_for("No more than 100 lb deadlifts and 20 lb overhead")
        press = exercise(
            "db_shoulder_press", "Dumbbell shoulder press", load="the 50 lb dumbbells", workaround="elbows forward"
        )
        got = reasons(b, press)
        self.assertTrue(refused(got, "50 lb is above the limit"), got)


class OverheadTest(unittest.TestCase):
    PRESSES = (
        ("db_shoulder_press", "Dumbbell shoulder press"),
        ("machine_shoulder_press", "Machine shoulder press"),
        ("kb_press", "Kettlebell press"),
        ("pull_up", "Pull-up"),
        ("med_ball_slam", "Medicine ball slam"),
        ("kb_turkish_getup", "Kettlebell Turkish get-up"),
        ("lat_pulldown", "Lat pulldown"),
    )

    # a move only named: each one going overhead needs a workaround; ruled out, each is refused (round 32)
    NAMED = "Overhead work flares up my neck"

    def test_the_brief_marks_each(self):
        b = brief_for(self.NAMED, **GYM)
        by_id = {e["id"]: e for e in b["exercises"]}
        for ex_id, _ in self.PRESSES:
            with self.subTest(ex_id=ex_id):
                self.assertIn("overhead", by_id[ex_id]["loads_limit"])

    def test_each_needs_a_workaround(self):
        b = brief_for(self.NAMED, **GYM)
        for ex_id, name in self.PRESSES:
            with self.subTest(ex_id=ex_id):
                got = reasons(b, exercise(ex_id, name))
                self.assertTrue(refused(got, "loads a limit in Your setup (overhead)"), got)

    def test_ruled_out_each_is_left_out_and_refused(self):
        b = brief_for("Doctor said nothing overhead", **GYM)
        ids = {e["id"] for e in b["exercises"]}
        for ex_id, name in self.PRESSES:
            with self.subTest(ex_id=ex_id):
                self.assertNotIn(ex_id, ids)
                got = reasons(b, exercise(ex_id, name, workaround="the neck stays neutral"))
                self.assertTrue(refused(got, "Limits rule out overhead"), got)

    def test_a_habit_asking_for_one_is_refused(self):
        b = brief_for(self.NAMED, **GYM)
        got = reasons(b, exercise(), habits=["Do 10 pull-ups every morning"])
        self.assertTrue(refused(got, 'asks for "pull-ups"'), got)


if __name__ == "__main__":
    unittest.main()
