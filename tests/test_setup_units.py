"""What Your setup takes and how it reads back: the weights box in the user's units (U7), a type
before a value, and a file that can't be read (U14)."""

import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, read
from vitruvian import profile


def saved(max_weight, sysname="metric"):
    home = coach_home()
    setup = {**HOME_GYM, "equipment": {"dumbbells": {"weights": max_weight}}}
    out, code = helpers.run(home, "--units", sysname, "profile-save", json.dumps(setup))
    return home, out, code


def form_of(home, sysname="metric"):
    card, _ = helpers.run(home, "--units", sysname, "card")
    return card["plan"]["setup"]


class KilogramBoxTest(unittest.TestCase):
    def test_23_kg_saves_and_reads_back_as_23_kg(self):
        home, out, code = saved("23")
        self.assertEqual(code, 0, out)
        form = form_of(home)
        self.assertEqual(form["values"]["equipment"]["dumbbells"], "23")
        self.assertEqual(form["labels"]["weights_unit"], "kg")

    def test_the_stored_key_stays_pounds(self):
        home, _, _ = saved("23")
        stored = read(home, "training-profile.json")["equipment"]["dumbbells"]
        self.assertEqual(list(stored), ["weights_lb"])
        self.assertAlmostEqual(stored["weights_lb"][0], 50.706, places=3)

    def test_the_tab_and_the_brief_read_23_kg(self):
        home, out, _ = saved("23")
        self.assertIn("dumbbell 23 kg", out["line"])
        helpers.run(home, "--units", "metric", "plan-brief")
        self.assertEqual(read(home, "plan-brief.json")["weights_owned"][0]["weights"], ["23 kg"])

    def test_a_saved_box_saves_the_same(self):
        home, _, _ = saved("23")
        first = read(home, "training-profile.json")["equipment"]
        value = form_of(home)["values"]["equipment"]["dumbbells"]
        setup = {**HOME_GYM, "equipment": {"dumbbells": {"weights": value}}}
        helpers.run(home, "--units", "metric", "profile-save", json.dumps(setup))
        self.assertEqual(read(home, "training-profile.json")["equipment"], first)

    def test_a_half_kilo_stays_on_the_box(self):
        home, _, _ = saved("22.5")
        self.assertEqual(form_of(home)["values"]["equipment"]["dumbbells"], "22.5")

    def test_a_unit_typed_in_the_box_wins(self):
        home, _, _ = saved("50 lb")
        self.assertEqual(read(home, "training-profile.json")["equipment"]["dumbbells"]["weights_lb"], [50])
        home, _, _ = saved("23 kg", "us")
        self.assertAlmostEqual(
            read(home, "training-profile.json")["equipment"]["dumbbells"]["weights_lb"][0], 50.706, places=3
        )

    def test_the_limit_reads_after_the_conversion(self):
        _, out, code = saved("500")
        self.assertEqual(code, 1, out)
        self.assertEqual(
            out["reasons"],
            ["equipment.dumbbells.weights must be a list like 16, 24, 32 or a range like 2–24, in kilograms"],
        )


class PoundsBoxTest(unittest.TestCase):
    def test_a_us_box_is_as_it_was(self):
        home, out, code = saved("50", "us")
        self.assertEqual(code, 0, out)
        form = form_of(home, "us")
        self.assertEqual(form["values"]["equipment"]["dumbbells"], "50")
        self.assertEqual(form["labels"]["weights_unit"], "lb")
        self.assertEqual(read(home, "training-profile.json")["equipment"]["dumbbells"]["weights_lb"], [50])

    def test_a_refusal_says_pounds(self):
        _, out, code = saved("heavy", "us")
        self.assertEqual(code, 1, out)
        self.assertEqual(
            out["reasons"],
            ["equipment.dumbbells.weights must be a list like 35, 53, 75 or a range like 5–50, in pounds"],
        )

    def test_a_python_default_is_pounds(self):
        self.assertEqual(profile.box_weight(50, "us"), "50")


class TypeFirstTest(unittest.TestCase):
    """U14: `true` and 4.0 passed as days ("True days"), and a list crashed with no JSON (M-117)."""

    def refused(self, **over):
        _, code = helpers.run(coach_home(), "profile-save", json.dumps({**HOME_GYM, **over}))
        return code == 1

    def test_days_are_whole_numbers(self):
        for days in (True, 4.0, "4", None):
            self.assertTrue(self.refused(days_per_week=days), days)

    def test_minutes_are_whole_numbers(self):
        self.assertTrue(self.refused(minutes_per_session=60.0))

    def test_a_list_for_a_kind_is_refused_with_json(self):
        self.assertTrue(self.refused(where={"kind": [], "place": ""}))

    def test_the_real_values_pass(self):
        self.assertFalse(self.refused(days_per_week=4, minutes_per_session=60))


class BirthYearTest(unittest.TestCase):
    def test_a_superscript_is_refused_with_json(self):
        out, code = helpers.run(coach_home(), "details-save", json.dumps({"birth_year": "²"}))
        self.assertEqual(code, 1, out)
        self.assertIn("Enter a birth year", out["reasons"][0])


class UnreadableSetupTest(unittest.TestCase):
    """U14: a corrupt or old setup read as none with no word, and the Limits looked gone (M-119)."""

    def plan_of(self, text):
        home = coach_home()
        with open(os.path.join(home, profile.FILE), "w", encoding="utf-8") as f:
            f.write(text)
        return helpers.run(home, "card")[0]["plan"]

    def test_a_corrupt_file_says_so(self):
        self.assertEqual(self.plan_of("{not json")["profile_line"], "Your saved setup couldn't be read.")

    def test_an_old_format_says_so(self):
        self.assertEqual(self.plan_of('{"format": 1}')["profile_line"], "Your saved setup couldn't be read.")

    def test_no_file_says_nothing(self):
        self.assertEqual(helpers.run(coach_home(), "card")[0]["plan"]["profile_line"], "")


if __name__ == "__main__":
    unittest.main()
