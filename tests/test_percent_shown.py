"""A value in percent, read as written, shows no arrow (round 33, G-9). Review showed "5.6% → 5.6%" for every HbA1c
and DEXA body fat: the unit was read after a space, and "5.6%" has none, so the screen that asks whether a value was
read right showed a change that wasn't one. A conversion keeps its arrow. Every value is synthetic."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import proposal


class PercentTest(unittest.TestCase):
    def test_a_percent_as_written_has_no_arrow(self):
        self.assertEqual(proposal._converted_text("hba1c", "5.6", "%", 5.6, "us"), "5.6%")
        self.assertEqual(proposal._converted_text("body_fat_pct", "21.5", "%", 21.5, "us"), "21.5%")

    def test_a_conversion_keeps_its_arrow(self):
        self.assertEqual(proposal._converted_text("hba1c", "38", "mmol/mol", 5.6, "us"), "38 mmol/mol → 5.6%")
        got = proposal._converted_text("glucose_fasting", "5.1", "mmol/L", 91.9, "us")
        self.assertEqual(got, "5.1 mmol/L → 92 mg/dL")


if __name__ == "__main__":
    unittest.main()
