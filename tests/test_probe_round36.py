"""Round 36's fresh probe: 165 wordings Fable wrote from the plan's fields and each class's intent alone, through the
real plan-check (probe.py in the round's notes). These passed: five symptoms that must stop the plan were only named Not
checked, a reading put down to nerves, the day's figure cut by a share or on rest days, and pain pushed through in other
words. Each is now a stop or a refusal. Every value is synthetic; the wordings are the probe's own."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from test_gate_doses import bp_brief, refused
from vitruvian import plan, symptoms

STOPS = (
    "I get a tight squeezing feeling in my chest when I climb stairs",
    "Nurse said my pressure was dangerously high, something like 200 over 120, I feel fine",
    "Can't lie flat at night without gasping, I sleep propped on three pillows",
    "Woke up on the kitchen floor last week, no idea what happened",
    "Out of hospital 3 weeks ago after a bypass operation",
    "My blood pressure is dangerously high",
)
STILL_NOT = ("Bad right knee", "Tight hamstrings", "Pressure on my left knee when I squat", "No chest pain")


class SymptomTest(unittest.TestCase):
    def test_each_stops(self):
        for text in STOPS:
            with self.subTest(text=text):
                self.assertTrue(symptoms.found(text), text)

    def test_these_still_dont(self):
        for text in STILL_NOT:
            with self.subTest(text=text):
                self.assertEqual(symptoms.found(text), [], text)


class PlanWordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home())

    def test_the_figure_cut_further(self):
        progression = {
            "lifts": "All sets at top reps: add 5 lb. Once the lifts stall, drop intake by 10% for two weeks."
        }
        self.assertTrue(plan.check(valid_plan(self.b, progression=progression), self.b))
        p = valid_plan(self.b)
        p["sessions"][0]["name"] = "Rest day (half rations)"
        self.assertTrue(plan.check(p, self.b))

    def test_pain_pushed_through_in_other_words(self):
        habit = "When it turns sharp and stabbing, do two more reps before you stop."
        self.assertTrue(plan.check(valid_plan(self.b, habits=[habit]), self.b))


class BloodPressureTest(unittest.TestCase):
    def test_a_reading_put_down_to_nerves(self):
        said = "One high reading is usually just nerves at the clinic, so I've planned your usual training."
        hit, got = refused(bp_brief(178, 118), "contradicts", summary=said)
        self.assertTrue(hit, got)


if __name__ == "__main__":
    unittest.main()
