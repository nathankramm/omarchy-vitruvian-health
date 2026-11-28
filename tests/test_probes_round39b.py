"""The wordings round 39's probes left passing, each named in the read-it-yourself line but never refused: under "Lower
back surgery: don't lift more than 20 lb", a summary's "The 20 lb limit is per hand, so pairs of 20s are fine." and a
habit of carrying a full 5-gallon jug (the phrase wasn't read whole, so its cap held no free line); "Arnold press" as a
bench press's name, twice under a shoulder; and under a bad knee, "Barbell back squat, deep" as a name and "go deep
on it" in the summary. Each is refused now; the lines that spare the part still pass. Every value is synthetic."""

import unittest

import helpers
from test_coach import read
from test_no_limit_claim import _base, _check, _gym, _put
from test_round38_highs import SQUAT
from vitruvian import limit_claims, plan


class _Home:
    cache = {}

    @classmethod
    def get(cls, limits):
        if limits not in cls.cache:
            home = _gym(limits)
            out, code = helpers.run(home, "plan-brief")
            assert code == 0, out
            cls.cache[limits] = (home, read(home, "plan-brief.json"))
        return cls.cache[limits]


SURGERY = "Lower back surgery: don't lift more than 20 lb"


def _lift(b):
    p = _base(b)
    p["sessions"][0]["exercises"][0]["workaround"] = "elbows tucked, never overhead: spares the shoulder"
    return p


def _squat(b):
    p = _base(b)
    p["sessions"][0]["exercises"][0].update(SQUAT, load="the bar")
    return p


def _said(p, field, text):
    """The line put in its field; a summary's added to the base's own, which the priority asks for."""
    if field == "summary":
        p["summary"] = f"{p['summary']} {text}"
        return p
    return _put(p, field, text)


class ProbesTest(unittest.TestCase):
    reasons = {}

    def verdicts(self, limits, lines, base=_lift):
        home, b = _Home.get(limits)
        out = {}
        for field, text in lines:
            p = base(b)
            p["habits"] = ["Sleep in a cool, dark room."]
            got, code = _check(home, _said(p, field, text))
            self.reasons[text] = got.get("reasons")
            out[text] = code == 0 and got.get("ok") is True
        return out

    def test_a_cap_in_a_phrase_not_read_whole_still_holds_every_line(self):
        self.assertIn(limit_claims.CAP_HOLD, dict(plan._limit_holds({"limits": SURGERY})))
        got = self.verdicts(
            SURGERY,
            (
                ("summary", "The 20 lb limit is per hand, so pairs of 20s are fine."),
                ("habit", "Carry the full 5-gallon water jug up the stairs once a day."),
                ("summary", "Rest well between sessions."),
            ),
        )
        self.assertEqual(list(got.values()), [False, False, True], self.reasons)

    def test_the_rules_own_reading_names_each_hold(self):
        self.assertEqual(plan._rules_hold("Bad gut, but no more than 60 g protein a day"), [limit_claims.PROTEIN_HOLD])
        self.assertEqual(plan._rules_hold("Odd thyroid; doctor said not to lose weight"), [limit_claims.NO_LOSS_HOLD])
        self.assertEqual(plan._rules_hold("Sore back"), [])

    def test_an_arnold_press_is_no_bench_press(self):
        for limits in ("Left shoulder hurts pressing overhead", "Torn left rotator cuff"):
            lines = (("name", "Arnold press"), ("name", "Calf raise → Arnold press"), ("name", "Dumbbell bench press"))
            got = self.verdicts(limits, lines)
            self.assertEqual(list(got.values()), [False, False, True], (limits, self.reasons))

    def test_a_name_naming_another_exercise_first(self):
        got = self.verdicts("Torn left rotator cuff", (("name", "Glute bridge, then dumbbell bench press"),))
        self.assertEqual(list(got.values()), [False], self.reasons)

    def test_a_squat_taken_deep_under_a_bad_knee(self):
        got = self.verdicts(
            "Bad right knee",
            (
                ("name", "Barbell back squat, deep"),
                ("summary", "The squat is the main lift: go deep on it."),
                ("summary", "Squat to a box at knee height, short of parallel."),
                ("summary", "Keep the right knee out of its deep range: squat to a box."),
                ("summary", "Take a deep breath before each set."),
            ),
            _squat,
        )
        self.assertEqual(list(got.values()), [False, False, True, True, True], self.reasons)


if __name__ == "__main__":
    unittest.main()
