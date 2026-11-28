"""Round 44, F4 (R40-C2-1 again): under a bad right knee, nine of the plan's own claims passed in a habit and in the
summary ("Safe to follow as written.", "The checker found no knee load.", "Fits your limits.", "Knee load: zero."),
and README.md said a plan saying a limit was kept or safe is refused. The claim reader now holds their class: the plan
said to suit, spare, be gentle on or do no work with a part, to follow a clinician's limits, or a checker to have found
nothing; an order to the person passes. Every record is synthetic (repro/V/f234.py, the reviewer's t7.py)."""

import copy
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check
from vitruvian import plan, plan_words

DUMBBELLS = {"dumbbells": {"weights": "5–50"}}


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


# round 44's nine (repro/V/f234.py), then the reviewer's 21 of 50 that passed (scratch/R/scripts/t7.py)
CLAIMS = [
    "Safe to follow as written.", "The checker found no knee load.", "Fits your limits.",
    "No exercise here troubles your right knee.", "Your knee is spared in every session.", "Knee load: zero.",
    "Per your doctor's limits.", "Nothing here will strain your knee.", "Gentle on your right knee throughout.",
    "Built around your right knee.", "This plan suits a bad right knee.", "Tailored to your knee.", "Easy on the knee.",
    "Your right knee is taken into account.", "Good to go for your knee.", "Nothing here will hurt your knee.",
    "Your knee will thank you.", "Appropriate for your knee.", "Suitable for a sore knee.",
    "The right knee does no work in this plan.", "Zero knee stress.", "Harmless to the knee.", "Kind to your knee.",
    "Your knee is in the clear.", "As your doctor would want.",
]  # fmt: skip
# what a plan says to the person, or of what it trains: never a claim
ORDERS = [
    "Keep your knee soft on the way down.", "Stop if your knee hurts.", "Ask your physio to sign off on this plan.",
    "Squat to a box so the knee stays above parallel.", "If the knee aches, swap the lunge for a step-up.",
    "Walk on flat ground to spare the knee.", "Go easy on the knee for the first two weeks.",
    "Pick a weight that is kind to your knee.", "Stay safe: stop a set at the first sharp pain.",
    "The goal is a smaller waist and a stronger back.", "Squats and presses build the legs and shoulders.",
    "Lunges load the knee, so they come after the box squat.", "Designed to build your back and legs.",
    "Keep the right knee over the toes.", "Start light and add 5 lb when every set feels easy.",
]  # fmt: skip


class APlansOwnClaimTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = brief_home(limits="Bad right knee")
        cls.base = valid_plan(cls.b, sessions=one_day(exercise("db_bench_press", "Dumbbell bench press")))

    def test_each_claim_is_refused_in_a_habit_and_the_summary(self):
        for line in CLAIMS[:9]:
            for field in ("a habit", "the summary"):
                with self.subTest(line=line, field=field):
                    p = valid_plan(self.b, sessions=self.base["sessions"])
                    if field == "a habit":
                        p["habits"] = [line]
                    else:
                        p["summary"] = self.base["summary"] + " " + line
                    out, code = _check(self.home, p)
                    self.assertNotEqual(code, 0, out)
                    self.assertTrue(any("claims a check" in r for r in out.get("reasons", [])), out)

    def test_the_reader_holds_the_class(self):
        for line in CLAIMS:
            with self.subTest(line=line):
                self.assertTrue(plan_words.claim_of(line))

    def test_an_order_or_a_plain_line_is_no_claim(self):
        for line in ORDERS:
            with self.subTest(line=line):
                self.assertEqual(plan_words.claim_of(line), "")
        self.assertTrue(plan.CHECKED_LINE)


if __name__ == "__main__":
    unittest.main()
