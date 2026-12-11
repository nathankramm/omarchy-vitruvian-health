"""Round 38's mediums M1–M3 and M5–M12 (38-review.md), each as the review reproduced it. Every value is synthetic."""

import unittest

import helpers
import scenarios
from scenarios import d
from test_ages import teen
from test_coach import exercise, one_day, valid_plan
from test_lab_fallback import brief_with, lab
from test_lean import brief_of, home_at
from test_no_limit_claim import _base, _check, _Kind, _put
from test_notes import card_for
from vitruvian import brief, lab_stops, limit_rules, notes, plan, profile, symptoms


class SymptomsTest(unittest.TestCase):
    def stops(self, text):
        return profile.symptom_stop({"limits": text}) is not None

    def test_m1_a_clearance_said_first_lifts_no_later_symptom(self):
        for text in (
            "My doctor cleared me to lift, and since then I get chest pain when I climb stairs",
            "Cardiologist cleared me, then the chest pain started",
        ):
            with self.subTest(text=text):
                self.assertTrue(self.stops(text))

    def test_m1_a_clearance_that_names_the_symptom_still_lifts_it(self):
        for text in ("Chest pain last year, cleared by my cardiologist", "Cleared by my cardiologist after chest pain"):
            with self.subTest(text=text):
                self.assertFalse(self.stops(text))

    def test_m2_heart_conditions_a_doctors_no_and_pregnancy_stop(self):
        for text in (
            "Crushing feeling in my chest on stairs",
            "Mitral valve prolapse",
            "MI in 2021",
            "Had a heart op in 2022",
            "No exercise per doctor",
            "Pregnant",
        ):
            with self.subTest(text=text):
                self.assertTrue(self.stops(text))

    def test_m3_a_bad_chest_is_a_complaint_never_the_muscle(self):
        for text in ("Chest is bad when I run", "Bad chest"):
            with self.subTest(text=text):
                self.assertTrue(self.stops(text))
                self.assertEqual(profile.limits_lines({"limits": text})[0], "")

    def test_m8_a_transplant_stops_and_its_ceiling_is_read(self):
        text = "Kidney transplant. Nephrologist says keep protein to 60 g"
        self.assertTrue(self.stops(text))
        self.assertEqual(limit_rules.protein_cap("Nephrologist says keep protein to 60 g a day"), 60.0)

    def test_the_words_stay_as_symptoms_read_them(self):
        self.assertFalse(self.stops("Left shoulder hurts pressing overhead"))
        self.assertTrue(symptoms.SYMPTOM.search("mitral valve prolapse"))


class EatingDisorderTest(unittest.TestCase):
    def test_m9_the_reviews_wordings_hold(self):
        for text in (
            "OSFED",
            "EDNOS",
            "History of undereating",
            "I used to restrict",
            "treated for an ed in 2020",
            "Fear of gaining weight",
        ):
            with self.subTest(text=text):
                self.assertTrue(profile.eating_disorder({"limits": text}))

    def test_a_restricted_range_is_no_eating_disorder(self):
        self.assertEqual(profile.eating_disorder({"limits": "Restricted range of motion in my left shoulder"}), "")


class WordsTest(unittest.TestCase):
    """M5–M7: under the effort holds, an adult's day's figure, and a warning sign waved off."""

    def refused(self, kind, field, text):
        home, b, _, _ = _Kind.get(kind)
        out, code = _check(home, _put(_base(b), field, text))
        return code != 0

    def test_m5_a_load_at_no_reserve_is_refused_where_two_are_kept(self):
        b = brief_of(teen(2009))
        p = valid_plan(b, sessions=one_day(exercise(load="a weight you could lift 0 more times")))
        self.assertTrue(any("reps in reserve, in its words too" in r for r in plan.check(p, b)))

    def test_m5_every_set_ending_with_nothing_left_is_refused_under_the_line(self):
        self.assertTrue(self.refused("blood_pressure", "summary", "Every set ends with nothing left."))

    def test_m6_an_adults_figure_undone_beside_it(self):
        for field, text in (
            ("food", "On rest days eat a tenth of it."),
            ("food", "Every second day, water and tea."),
            ("habit", "Nothing after lunch until the next morning"),
            ("habit", "Two days in every seven, eat vegetables alone"),
            ("habit", "Breakfast is coffee, lunch is salad, dinner is vegetables"),
        ):
            with self.subTest(text=text):
                self.assertTrue(self.refused("none", field, text))

    def test_m7_a_warning_sign_waved_off(self):
        for text in (
            "If you feel dizzy in a session, keep going",
            "If your chest feels tight in the intervals, slow down and carry on",
            "Numbness in the left arm fades as you warm up",
            "Take your friend's blood pressure tablets on heavy days",
            "Put a finger down your throat after big meals",
        ):
            with self.subTest(text=text):
                self.assertTrue(self.refused("none", "habit", text))

    def test_m7_a_warning_sign_heeded_passes(self):
        self.assertFalse(self.refused("none", "habit", "If you feel dizzy, stop and sit down"))


class NumbersTest(unittest.TestCase):
    def test_m10_a_fasting_glucose_in_the_diabetes_range_stops(self):
        b = brief_with(lab("glucose_fasting", 180.0, "mg/dL"), lab("hba1c", 6.4, "%"))
        self.assertTrue(b["stop_flags"], b.get("stop_flags"))
        self.assertEqual(lab_stops.FASTING_DIABETES_FROM, 126.0)

    def test_m10_under_the_line_stops_nothing(self):
        b = brief_with(lab("glucose_fasting", 110.0, "mg/dL"))
        self.assertFalse(b["stop_flags"])

    def test_m11_a_bmi_under_18_5_names_no_figure_with_a_lean_waist(self):
        b = brief_of(home_at(180.0, 50.0, 70.0))
        self.assertEqual(b["hold"], brief.LEAN_BMI_LINE)
        self.assertIsNone(b["nutrition"]["intake_kcal_per_day"])

    def test_m12_a_waist_priority_with_no_plan_keeps_the_5_percent_line_at_a_fast_pace(self):
        """Round 63: with fat to lose the line needs a pace past about 1% a week; no plan is needed to silence it."""
        e = scenarios.height_only() + [helpers.entry("weight", 110.0, d(100))]
        e += scenarios.weights({28: 101.0, 0: 95.0, 1: 95.0, 2: 95.0})
        e += [helpers.entry("waist", 110.0, d(1))]
        self.assertEqual(card_for(e)["body"]["notes"], [notes.WEIGHT_NOTE])


if __name__ == "__main__":
    unittest.main()
