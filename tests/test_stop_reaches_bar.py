"""A stop reaches the bar (round 30, M9). After 185/125 the window said "Seek medical care now." on Health and Plan, but
a person who typed the reading and closed the window saw a plain bar and "Check-in due" in the hover. A stop now paints
the bar's attention and leads the hover. Every value is synthetic."""

import unittest

import helpers
from test_bp_stop_holds import bp, home_with
from test_symptoms import stopped


def card(home):
    return helpers.run(home, "card")[0]


class StopTest(unittest.TestCase):
    def test_a_blood_pressure_stop(self):
        got = card(home_with(bp(1, 185, 125)))
        self.assertTrue(got["bar"]["attention"])
        first = got["quick"]["lines"][0]
        self.assertIn("Seek medical care now.", first["text"])
        self.assertTrue(first["attention"])

    def test_a_symptom_stop(self):
        home, _ = stopped("Chest pain when running")
        got = card(home)
        self.assertTrue(got["bar"]["attention"])
        self.assertIn("Ask your doctor before training with this.", got["quick"]["lines"][0]["text"])

    def test_no_stop_no_line(self):
        got = card(home_with(bp(1, 128, 82)))
        self.assertFalse(any("Seek medical care" in line["text"] for line in got["quick"]["lines"]))


if __name__ == "__main__":
    unittest.main()
