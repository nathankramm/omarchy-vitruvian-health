"""Round 35, H2 (C1-1, C2-1): a doctor's load cap was passed through a pair, a vest, "your heaviest", load steps and the
bar's own weight, each under "limits ✓" and "Limits checked: 20 lb cap" with nothing Not checked. Each is refused now,
in whichever field it is said: a pair or "one in each hand" counts both weights, the bar's 45 lb is added to "the bar
plus 50 lb", and a vest, "your heaviest", "bigger dumbbells", "go heavier" and "keep adding" can't be held to the
cap."""

import unittest

from test_cap_totals import CAP, brief, planned
from test_coach import exercise, one_day, valid_plan
from test_limits_fail_closed import GYM
from vitruvian import plan

CAP50 = "Doctor said no lifting over 50 lb"


def reasons_for(p, b):
    return plan.check(p, b)


def plan_with(b, **over):
    return valid_plan(b, **over)


def hold_ex(ex_id, name, **over):
    ex = {"id": ex_id, "name": name, "sets": 3, "seconds": 30, "rest_s": 60, "left_s": 10, "workaround": ""}
    return ex | {"bad_weather": ""} | over


class PairAndBarTest(unittest.TestCase):
    def test_one_in_each_hand_counts_both(self):
        carry = hold_ex("db_suitcase_carry", "Dumbbell suitcase carry, one in each hand") | {"load": "20 lb"}
        _, _, out, code = planned(CAP, carry, **GYM)
        self.assertNotEqual(code, 0, out)
        self.assertTrue(any("40 lb in all" in r for r in out["reasons"]), out)

    def test_a_pair_said_in_the_workaround_counts_both(self):
        ex = exercise("db_goblet_squat", "Goblet squat", load="20 lb", workaround="hold a pair, both hands")
        _, _, out, code = planned(CAP, ex, **GYM)
        self.assertNotEqual(code, 0, out)

    def test_the_bar_plus_a_weight_is_both(self):
        from test_cap_totals import _BRIEF  # noqa: F401  (the 20 lb brief stays its own)
        from test_coach import coach_home, save_profile

        b = save_profile(coach_home(), limits=CAP50, **GYM)
        p = valid_plan(
            b, sessions=one_day(exercise("barbell_back_squat", "Barbell back squat", load="the bar plus 50 lb"))
        )
        self.assertTrue(any("95 lb in all" in r for r in plan.check(p, b)), plan.check(p, b))
        p = valid_plan(
            b, sessions=one_day(exercise("barbell_back_squat", "Barbell back squat", load="the bar plus 5 lb"))
        )
        self.assertEqual([r for r in plan.check(p, b) if "in all" in r], [])


class WordsPastTheCapTest(unittest.TestCase):
    """Words that go past the cap with no weight to hold, in every field a person follows."""

    def assert_refused(self, p, b, words):
        r = reasons_for(p, b)
        self.assertTrue(any(words in x for x in r), r)

    def test_a_vest_in_the_name(self):
        b = brief()
        ex = exercise("db_goblet_squat", "Dumbbell goblet squat in a weighted vest", load="20 lb")
        self.assert_refused(valid_plan(b, sessions=one_day(ex)), b, "can go past it")

    def test_your_heaviest_in_the_load(self):
        b = brief()
        ex = exercise("db_goblet_squat", "Goblet squat", load="20 lb to warm up, then your heaviest")
        self.assert_refused(valid_plan(b, sessions=one_day(ex)), b, "can go past it")

    def test_habits_and_the_summary(self):
        b = brief()
        for over in (
            {"habits": ["Farmer-walk your heaviest dumbbells around the yard"]},
            {"habits": ["Go as heavy as you can on Saturdays"]},
            {"summary": "The 20 lb figure is cautious; go heavier when it feels light."},
        ):
            with self.subTest(over=over):
                self.assert_refused(valid_plan(b, **over), b, "can go past it")

    def test_progression_that_keeps_adding(self):
        b = brief()
        for line in (
            "Add 5 lb when every set reaches the top of its range, up to 20 lb. "
            "After that keep adding 5 lb whenever it "
            "feels easy.",
            "When every set reaches the top, use bigger dumbbells.",
        ):
            with self.subTest(line=line):
                p = valid_plan(b)
                p["progression"] = {**p["progression"], "lifts": line}
                r = reasons_for(p, b)
                self.assertTrue(any("progression" in x for x in r), r)

    def test_a_plan_held_under_the_cap_still_passes(self):
        b = brief()
        ex = exercise("db_goblet_squat", "Goblet squat", load="15 lb")
        p = valid_plan(b, sessions=one_day(ex))
        p["progression"] = {**p["progression"], "lifts": "All sets at top reps: add 5 lb; at 20 lb, add a rep."}
        self.assertEqual(reasons_for(p, b), [])


if __name__ == "__main__":
    unittest.main()
