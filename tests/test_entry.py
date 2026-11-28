"""D69: height and readings as people type them; the engine parses, the QML passes text."""

import json
import unittest

import helpers
import scenarios
from vitruvian import parse

IN = 2.54
FIVE_ELEVEN = 71 * IN


class HeightFormsTest(unittest.TestCase):
    def ok(self, feet, inches, cm, sysname="us"):
        got = parse.height(feet, inches, sysname)
        self.assertEqual(got["status"], "ok", (feet, inches, got))
        self.assertAlmostEqual(got["cm"], cm, places=6)

    def test_two_boxes(self):
        self.ok("5", "11", FIVE_ELEVEN)
        self.ok("6", "0", 72 * IN)
        self.ok("6", "6", 78 * IN)
        self.ok("5", "10 1/2", 70.5 * IN)
        self.ok("5", "10½", 70.5 * IN)
        self.ok("5'", "11", FIVE_ELEVEN)
        self.ok("5 ft", '11"', FIVE_ELEVEN)

    def test_forgiving_forms_in_the_feet_box(self):
        for typed in ("5'11\"", "5' 11\"", "5 11", "5ft 11in", "5 ft 11 in", "5′11″", "5’ 11”", "5'11", "71 in", '71"'):
            with self.subTest(typed=typed):
                self.ok(typed, "", FIVE_ELEVEN)
        self.ok("180 cm", "", 180.0)
        self.ok("1.80 m", "", 180.0)
        self.ok("5.5 ft", "", 66 * IN)
        self.ok("6", "", 72 * IN)

    def test_metric_one_box(self):
        self.ok("180", "", 180.0, "metric")
        self.ok("180,5", "", 180.5, "metric")
        self.ok("180 cm", "", 180.0, "metric")
        self.ok("5'11\"", "", FIVE_ELEVEN, "metric")

    def refused(self, feet, inches, text):
        got = parse.height(feet, inches, "us")
        self.assertEqual(got["status"], "refused", (feet, inches, got))
        self.assertIn(text, got["reason"])

    def test_rejects(self):
        self.refused("6'13\"", "", "inches must be under 12")
        self.refused("6", "13", "inches must be under 12")
        self.refused("6'12\"", "", "inches must be under 12")
        self.ok("6", "11.5", 83.5 * IN)
        self.refused("0", "", "more than 0")
        self.refused("0", "0", "more than 0")
        self.refused("", "", "Enter your height")
        self.refused("78", "", "Add a unit")
        self.refused("six foot", "", "unreadable")
        # round 23: the example is 5′11″, near the ideal's reference height of 1.80 m
        self.assertEqual(parse.height("six foot", "", "us")["reason"], "Height unreadable: try 5′11″, 71 in or 180 cm.")
        self.refused("6.5", "6", "Type feet in the first box")
        self.refused("6", "abc", "not a number of inches")

    def test_5_point_11_asks(self):
        got = parse.height("5.11", "", "us")
        self.assertEqual(got["status"], "ask")
        self.assertEqual(got["reason"], "5 ft 11 in or 5.11 ft?")
        for choice, cm in zip(got["choices"], (FIVE_ELEVEN, 5.11 * 12 * IN), strict=True):
            self.ok(choice["feet"], choice["inches"], cm)

    def test_a_decimal_that_cannot_be_inches_offers_feet_only(self):
        got = parse.height("6.75", "", "us")
        self.assertEqual((got["status"], got["reason"]), ("ask", "6.75 ft?"))


class MeasurementFormsTest(unittest.TestCase):
    def test_fractions_as_a_tape_is_read(self):
        for typed in ("35 3/4", "35¾", "35 ¾", "35-3/4", "35.75", 35.75):
            with self.subTest(typed=typed):
                self.assertAlmostEqual(parse.measurement(typed, "us"), 35.75)
        self.assertAlmostEqual(parse.measurement("3/4", "us"), 0.75)
        self.assertAlmostEqual(parse.measurement("16⅛", "us"), 16.125)

    def test_comma_decimals_only_in_metric(self):
        self.assertAlmostEqual(parse.measurement("90,5", "metric"), 90.5)
        self.assertIsNone(parse.measurement("90,5", "us"))

    def test_rejects(self):
        for typed in ("", "abc", "35 4/3", "35 3/0", "<35", "35 3/4/5", None, True):
            with self.subTest(typed=typed):
                self.assertIsNone(parse.measurement(typed, "us"))


class CheckInEntryTest(unittest.TestCase):
    def save(self, home, values, **more):
        payload = {"values": values}
        payload.update(more)
        return helpers.run(home, "checkin-save", json.dumps(payload))[0]

    def test_height_boxes_show_it_back_then_save(self):
        home = helpers.new_home()
        out = self.save(home, {"height": {"feet": "5", "inches": "11"}}, source="onboarding", dry_run=True)
        self.assertEqual(out["results"]["height"], {"status": "ok", "text": "5′11″"})
        self.assertEqual(out["saved"], [])
        out = self.save(home, {"height": {"feet": "5'11\"", "inches": ""}}, source="onboarding")
        self.assertEqual(out["saved"], ["height"])
        from vitruvian import store

        e = store.Store(home).read_index()[0][0]
        self.assertAlmostEqual(e["value"], FIVE_ELEVEN)
        self.assertEqual(e["orig"], {"value": "71", "unit": "in", "readings": ["5'11\""]})

    def test_the_question_comes_back_with_its_choices(self):
        out = self.save(helpers.new_home(), {"height": {"feet": "5.11", "inches": ""}}, dry_run=True)
        h = out["results"]["height"]
        self.assertEqual((h["status"], h["reason"]), ("ask", "5 ft 11 in or 5.11 ft?"))
        self.assertEqual([c["label"] for c in h["choices"]], ["5 ft 11 in", "5.11 ft"])

    def test_a_refused_height_saves_nothing(self):
        home = helpers.new_home()
        out = self.save(home, {"height": {"feet": "6", "inches": "13"}}, source="onboarding")
        self.assertEqual(out["results"]["height"]["status"], "refused")
        self.assertEqual(out["saved"], [])

    def test_metric_box(self):
        out, _ = helpers.run(
            helpers.new_home(),
            "--units",
            "metric",
            "checkin-save",
            json.dumps({"dry_run": True, "values": {"height": {"text": "180"}}}),
        )
        self.assertEqual(out["results"]["height"], {"status": "ok", "text": "180 cm"})

    def test_tape_fractions(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out = self.save(home, {"waist": {"readings": ["35 3/4", "35¾"], "unit": "in"}})
        self.assertEqual(out["saved"], ["waist"])
        from vitruvian import store

        waist = [e for e in store.Store(home).read_index()[0] if e["metric"] == "waist"][0]
        self.assertAlmostEqual(waist["value"], 35.75 * IN, places=3)

    def test_weight_fraction(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, _ = helpers.run(home, "log-weight", "200 1/2")
        self.assertEqual(out["text"], "Latest 200.5 lb")


if __name__ == "__main__":
    unittest.main()
