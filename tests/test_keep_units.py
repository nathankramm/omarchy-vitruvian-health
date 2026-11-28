"""D183: a number stays with its unit where a line can wrap: "60" at the end of one line and "min" on
the next reads wrong. The card and the plan's page carry a non-breaking space; a box's own text doesn't,
because it goes back to the engine as typed."""

import json
import os
import re
import shutil
import unittest

import helpers
from vitruvian import plan_export, units

NBSP = " "
JOINER = "\u2060"
LOOSE = re.compile(r"\d (?:lb|kg|g|mg|in|cm|m|min|s|h|bpm|mmHg|kcal|days?|reps?|mL|mmol)\b")


def strings(value, path=""):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from strings(inner, f"{path}.{key}")
    elif isinstance(value, list):
        for inner in value:
            yield from strings(inner, f"{path}[]")
    elif isinstance(value, str):
        yield path, value


class KeepRangeTest(unittest.TestCase):
    """D185: "2,750–" at the end of one line and "3,350" on the next read wrong, as a split unit did."""

    def test_both_ends_stay_together(self):
        self.assertEqual(units.keep_together("2,750–3,350"), f"2,750–{JOINER}3,350")

    def test_with_its_unit_too(self):
        self.assertEqual(units.keep_together("6–8 reps"), f"6–{JOINER}8{NBSP}reps")
        self.assertEqual(units.keep_together("2,750–3,350 kcal a day"), f"2,750–{JOINER}3,350{NBSP}kcal a day")

    def test_each_range_in_a_line(self):
        got = units.keep_together("Protein 150–205 g, 40–50 g a meal.")
        self.assertEqual(got.count(JOINER), 2)

    def test_a_dash_between_words_stays_a_place_to_break(self):
        self.assertEqual(units.keep_together("hips – and neck"), "hips – and neck")
        self.assertEqual(units.keep_together("north–south"), "north–south")

    def test_a_box_keeps_its_range_as_typed(self):
        self.assertEqual(units.keep_together({"values": {"weights": "5–50"}}), {"values": {"weights": "5–50"}})


class KeepTogetherTest(unittest.TestCase):
    def test_a_unit_stays_with_its_number(self):
        got = units.keep_together("4 days a week · 60 min")
        self.assertEqual(got, f"4{NBSP}days a week · 60{NBSP}min")

    def test_each_kind_of_unit(self):
        for text in ("36.3 in", "200.6 lb", "91.0 kg", "120/80 mmHg", "58 bpm", "7 h", "120 s"):
            with self.subTest(text=text):
                self.assertEqual(units.keep_together(text), text.replace(" ", NBSP))

    def test_a_longer_unit_is_read_whole(self):
        self.assertEqual(units.keep_together("44 mL/kg/min"), f"44{NBSP}mL/kg/min")
        self.assertEqual(units.keep_together("5.1 mmol/L"), f"5.1{NBSP}mmol/L")
        self.assertEqual(units.keep_together("1.73 m²"), f"1.73{NBSP}m²")

    def test_a_number_with_no_unit_stays_as_it_is(self):
        for text in ("Due Nov 16", "2 of your sites", "12 Oak Dr", "3 × 10"):
            with self.subTest(text=text):
                self.assertEqual(units.keep_together(text), text)

    def test_a_word_that_starts_like_a_unit_is_no_unit(self):
        self.assertEqual(units.keep_together("3 sessions"), "3 sessions")
        self.assertEqual(units.keep_together("2 inches"), "2 inches")

    def test_it_walks_a_card_and_keeps_its_shape(self):
        got = units.keep_together({"a": ["60 min"], "b": 60, "c": {"d": "2 h"}, "e": None})
        self.assertEqual(got, {"a": [f"60{NBSP}min"], "b": 60, "c": {"d": f"2{NBSP}h"}, "e": None})

    def test_a_box_keeps_what_was_typed(self):
        """A form's `values` go back to the engine: they stay as the person typed them."""
        self.assertEqual(
            units.keep_together({"values": {"weights": "35, 53 lb"}}), {"values": {"weights": "35, 53 lb"}}
        )


class TheCardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        cls.card = helpers.run(home, "card", raw=True)[0]

    def test_no_painted_line_can_split_a_number_from_its_unit(self):
        loose = [
            (path, text)
            for path, text in strings(self.card)
            if ".values" not in path and not path.startswith(".figure") and LOOSE.search(text)
        ]
        self.assertEqual(loose, [])

    def test_the_setup_line_keeps_its_minutes(self):
        self.assertIn(f"60{NBSP}min", self.card["plan"]["profile_line"])

    def test_the_tests_read_a_plain_space(self):
        """Every other suite compares words: helpers.run gives them a plain space."""
        home = helpers.new_home()
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        self.assertNotIn(NBSP, json.dumps(helpers.run(home, "card")[0], ensure_ascii=False))


PLANK = {"name": "Plank", "prescription": "3 × 30 s", "gear": "", "workaround": "", "bad_weather": ""}


class ThePlanPageTest(unittest.TestCase):
    def test_the_page_keeps_a_dose_together(self):
        doc = {
            "title": "Vitruvian plan",
            "date": "Oct 30, 2026",
            "focus": "Waist",
            "sessions": [
                {
                    "name": "Day 1",
                    "time": "about 31 min",
                    "exercises": [
                        {"name": "Plank", "prescription": "3 × 30 s", "gear": "", "workaround": "", "bad_weather": ""}
                    ],
                }
            ],
            "progression": ["Lifts: Add 5 lb at the top."],
            "habits": ["Walk 20 min."],
            "food": "Protein 150–205 g a day.",
            "protein_note": "",
            "doctor": [],
            "checked": "",
        }
        got = plan_export.page(doc)
        # a dose's unit in its own span, the regular weight (D195), the no-break space before it
        for text in (
            f'30{NBSP}<span class="unit">s</span>',
            f"5{NBSP}lb",
            f"20{NBSP}min",
            f"205</span>{NBSP}g",
            f"31{NBSP}min",
        ):
            self.assertIn(text, got)


if __name__ == "__main__":
    unittest.main()
