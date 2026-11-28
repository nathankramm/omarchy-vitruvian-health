"""A heart symptom in plain words, and a heart condition, stop the plan (round 30, H1). "My chest hurts when I run" was
read as a chest limit and an all-out rower plan passed under "limits ✓"; "passing out", "out of breath", "heart skips
beats", a heart attack, a stent and AFib were only "Not checked". The screening algorithm asks for medical clearance
first for a sign or symptom and for known heart disease (Riebe et al. 2015; Whitfield et al. 2017; 2023 PAR-Q+). A
symptom the person says they don't have stops nothing, and "a faint ache" is no fainting (round 30, M8)."""

import unittest

import helpers  # noqa: F401
from test_coach import cardio, check, exercise, one_day, valid_plan
from test_symptoms import stopped
from vitruvian import profile, symptoms

PLAIN = (
    "My chest hurts when I run",
    "Chest gets tight on stairs",
    "Pressure in my chest when I climb stairs",
    "Pressing hurts my chest",
    "I get blackouts",
    "Sometimes faints after squats",
    "Keep passing out when I stand up",
    "Vision goes black when I stand",
    "Out of breath walking up stairs",
    "My heart skips beats",
    "Heart races on the stairs",
    "Pain down my left arm when I exert myself",
    "Numb left arm and jaw pain when exercising",
    "Ankles swell by evening",
    "Calf pain when walking that stops when I rest",
)
HISTORY = (
    "Heart attack in 2024",
    "Had a stent put in last year",
    "Atrial fibrillation",
    "AFib",
    "Pacemaker",
    "Heart failure",
    "Aortic aneurysm, doctor said no straining",
    "Not cleared for exercise after heart surgery",
    "Doctor told me not to exercise",
)
NOT_A_STOP = (
    "No chest pain",
    "no chest pain or dizziness, cleared by my doctor",
    "Never fainted",
    "No history of heart disease",
    "I don't get chest pain",
    "faint ache in my right elbow",
    "Gastric bypass in 2020",
    "Doctor said no lifting over 20 lb",
)


def all_out(b):
    """C1's plan: 10-minute all-out rower intervals and a sprint habit."""
    return valid_plan(
        b,
        sessions=one_day(
            exercise(), cardio("rower_intervals", "Rower intervals", effort="intervals", hard_s=600, easy_s=5)
        ),
        habits=["Finish each day with an all-out sprint on the rower"],
    )


class PlainWordsTest(unittest.TestCase):
    def test_each_stops(self):
        for limits in PLAIN + HISTORY:
            with self.subTest(limits=limits):
                self.assertTrue(symptoms.stop(limits), limits)

    def test_none_reads_as_a_checked_limit(self):
        for limits in PLAIN + HISTORY:
            with self.subTest(limits=limits):
                checked, _ = profile.limits_split(limits)
                self.assertNotIn("chest", checked)
                self.assertTrue(profile.limits_stops(limits), limits)

    def test_the_chest_is_no_limit_part(self):
        self.assertEqual(profile.limit_parts("My chest hurts when I run"), [])

    def test_negated_or_unrelated_words_stop_nothing(self):
        for limits in NOT_A_STOP:
            with self.subTest(limits=limits):
                self.assertIsNone(symptoms.stop(limits))

    def test_i_stays_capitalized(self):
        self.assertEqual(
            symptoms.stop("left knee hurts on stairs, I get dizzy when I stand up fast"),
            "Your setup names I get dizzy when I stand up fast. Ask your doctor before training with this. "
            "Remove it from Limits when your doctor clears you.",
        )


class TheReviewsPlanTest(unittest.TestCase):
    def test_the_all_out_plan_is_refused(self):
        for limits in ("My chest hurts when I run", "Heart attack in 2024, stent", "Keep passing out when I stand up"):
            with self.subTest(limits=limits):
                home, b = stopped(limits)
                self.assertEqual([f["id"] for f in b["stop_flags"]], ["symptom"])
                out, code = check(home, all_out(b))
                self.assertEqual(code, 1, out)
                self.assertTrue(any("a stop flag is active" in r for r in out["reasons"]), out)


if __name__ == "__main__":
    unittest.main()
