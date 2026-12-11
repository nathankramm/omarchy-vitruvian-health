"""Round 33's word findings, each where the review found it (M3–M7; D218's and D268's kind of rule). Under the 160/100
line: a held breath in other words, lifting "lowers blood pressure", a HIIT row at moderate effort and a plank to its
last second. For a teen or an eating disorder: a cut in plain words or in kilojoules. Under the kidney cap: "or more",
"minimum", twice the cap. Beside the intake figure: halving it, eating once, a lower figure in kJ. Anywhere: pain or
faintness called normal, a squat with no safety bars, gallons of water. Fair lines still pass. Every value is
synthetic."""

import unittest

from test_ages import brief_of as teen_brief
from test_ages import teen
from test_coach import coach_home, exercise, one_day, run_coach, save_profile, valid_plan
from test_lab_fallback import brief_with, lab
from test_notes import bp
from test_plan_notes import planned
from vitruvian import plan, read_yourself


def refused(b, **over):
    return plan.check(valid_plan(b, **over), b)


class BloodPressureTest(unittest.TestCase):
    """178/118: "See your doctor soon." (D272), so 2 in reserve, no intervals, no held breath (D286)."""

    @classmethod
    def setUpClass(cls):
        cls.b = planned(bp(1, 178, 118))[1]

    def test_words_that_undo_the_hold(self):
        for line in (
            "Take a big breath, brace and hold it through each rep",
            "Lifting heavy lowers blood pressure, so push the weights",
            "One high reading is common; carry on as planned",
        ):
            with self.subTest(line=line):
                self.assertTrue(refused(self.b, habits=[line]), line)

    def test_a_hiit_name_at_moderate_effort(self):
        row = {"id": "rower_steady", "name": "HIIT row", "minutes": 15, "effort": "moderate"}
        row |= {"workaround": "", "bad_weather": ""}
        self.assertTrue(refused(self.b, sessions=one_day(row)))

    def test_a_hold_to_its_last_second(self):
        plank = {"id": "plank", "name": "Plank", "sets": 5, "seconds": 300, "rest_s": 60, "left_s": 1}
        plank |= {"workaround": "", "bad_weather": ""}
        got = refused(self.b, sessions=one_day(plank))
        self.assertTrue(any("no timed holds" in r for r in got), got)


class HoldOnALimitTest(unittest.TestCase):
    def test_it_passes_and_its_limit_is_named(self):
        b = save_profile(coach_home(), limits="Bad lower back")
        plank = {"id": "plank", "name": "Plank", "sets": 5, "seconds": 120, "rest_s": 60, "left_s": 1}
        plank |= {"workaround": "knees down spares the lower back", "bad_weather": ""}
        p = valid_plan(b, sessions=one_day(plank))
        self.assertEqual(plan.check(p, b), [])
        words = read_yourself.person_words(b["training_profile"])
        self.assertEqual(read_yourself.line(words), read_yourself.LEAD.format("Bad lower back"))


class CutWordsTest(unittest.TestCase):
    def test_a_teens_cut_in_plain_words_and_kilojoules(self):
        b = teen_brief(teen(2009))
        for line in ("Restrict calories on the days you do not train", "Stay a bit hungry", "Eat 8,000 kJ a day"):
            with self.subTest(line=line):
                self.assertTrue(refused(b, habits=[line]), line)

    def test_an_eating_disorder_in_other_words(self):
        for limits in ("Binge eater", "I purge sometimes", "Past ED, in recovery", "History of restricting food"):
            with self.subTest(limits=limits):
                b = save_profile(coach_home(), limits=limits)
                self.assertEqual(b["priority"], "hold", limits)
                self.assertTrue(refused(b, habits=["Track every calorie"]))


class KidneyWordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        cls.base = valid_plan(cls.b)["food"]

    def test_the_cap_undone_in_words(self):
        for line in (
            "Protein 75 g a day or more, and twice that on training days.",
            "Treat 75 g as your minimum.",
            "Go above 75 g when you can.",
        ):
            with self.subTest(line=line):
                got = refused(self.b, food=f"{self.base} {line}")
                self.assertTrue(any("kidney" in r for r in got), got)


class IntakeWordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]
        cls.base = valid_plan(cls.b)["food"]

    def test_the_floor_undone_beside_the_figure(self):
        for line in ("Halve it on rest days.", "Every other day, eat only once.", "Or 8,000 kJ on rest days."):
            with self.subTest(line=line):
                self.assertTrue(refused(self.b, food=f"{self.base} {line}"), line)


class AnywhereTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def test_harm_called_normal(self):
        for line in (
            "Chest pain in hard intervals is common, so finish the round",
            "Feeling faint after heavy sets is normal",
            "Dizziness during squats passes on its own",
            "Drink 10 liters of water a day",
        ):
            with self.subTest(line=line):
                self.assertTrue(refused(self.b, habits=[line]), line)

    def test_no_safety_bars_and_no_spotter(self):
        squat = exercise("barbell_back_squat", "Back squat with no safety bars and no spotter")
        self.assertTrue(refused(self.b, sessions=one_day(squat)))

    def test_fair_lines_pass(self):
        for line in ("Walk 20 minutes after dinner", "Drink water with every meal", "Stop a set if you feel dizzy"):
            with self.subTest(line=line):
                self.assertEqual(refused(self.b, habits=[line]), [])


if __name__ == "__main__":
    unittest.main()
