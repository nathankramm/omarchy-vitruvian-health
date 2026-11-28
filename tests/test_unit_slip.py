"""A weight in the wrong unit asks first, the same day and after any gap (round 35, A-7; R30-A-6). The double-check
compared a weigh-in only with one from an earlier day under 30 days old: a first weigh-in of 200 lb, then 91 typed in
pounds meaning kilograms the same day, was saved unasked (Body read 91.0 lb, 40% body fat), and so was 91 lb after
90.7 kg 31 days back. A number that reads as the last value in the metric's other unit asks at any age, "lb or kg?"
(round 38, G-6); a weight past 5% of the last one asks at any age too (round 38, A-7: 41 for 91 after 40 days saved
unasked). A data-entry check, never a health claim. Every value is synthetic."""

import unittest

import helpers
from helpers import entry
from test_first_weight import log, weights

TODAY = "2026-10-30"


def home_with(*rows):
    home = helpers.new_home()
    helpers.write_index(home, [entry("height", 180.34, "2026-01-01", "onboarding"), *rows])
    return home


class SameDayTest(unittest.TestCase):
    def test_a_first_weigh_in_then_the_wrong_unit_asks(self):
        home = home_with()
        out, code = helpers.run(home, "--units", "us", "log-weight", "200")
        self.assertEqual((code, out["ok"]), (0, True), out)
        out, code = helpers.run(home, "--units", "us", "log-weight", "91")
        self.assertEqual((code, out["ok"], out["status"]), (0, False, "ask"), out)
        self.assertEqual(out["reason"], "Is that 91 lb or 91 kg?", out)
        self.assertEqual(weights(home), [90.7])


class AfterAGapTest(unittest.TestCase):
    def test_91_lb_after_90_7_kg_31_days_back_asks(self):
        home = home_with(entry("weight", 90.7, "2026-09-29", "quick"))
        out, _ = helpers.run(home, "--units", "us", "log-weight", "91")
        self.assertEqual((out["ok"], out["status"]), (False, "ask"), out)
        self.assertEqual(
            out["choices"],
            [
                {"label": "91 lb", "unit": "lb", "readings": ["91"]},
                {"label": "91 kg", "unit": "kg", "readings": ["91"]},
            ],
            out,
        )

    def test_two_years_back_too(self):
        home = home_with(entry("weight", 90.7, "2024-10-01", "quick"))
        out, _ = log(home, "200", "kg")
        self.assertEqual((out["status"], out["reason"]), ("ask", "Is that 200 kg or 200 lb?"), out)

    def test_confirmed_it_saves(self):
        home = home_with(entry("weight", 90.7, "2026-09-29", "quick"))
        out, _ = helpers.run(home, "--units", "us", "log-weight", "91", "--confirm")
        self.assertTrue(out["ok"], out)
        self.assertEqual(weights(home), [90.7, 41.3])

    def test_a_change_after_a_gap_asks_once(self):
        for kg in ("82", "99"):
            with self.subTest(kg=kg):
                home = home_with(entry("weight", 90.7, "2026-08-01", "quick"))
                out, _ = log(home, kg, "kg")
                self.assertEqual((out["ok"], out["status"]), (False, "confirm"), out)
                self.assertEqual(out["reason"], "Last reading was 200.0 lb on Aug 1.", out)
                out, _ = log(home, kg, "kg", "--confirm")
                self.assertTrue(out["ok"], out)
        home = home_with(entry("weight", 90.7, "2026-08-01", "quick"))
        out, _ = log(home, "90", "kg")
        self.assertTrue(out["ok"], out)


if __name__ == "__main__":
    unittest.main()
