"""A gate lab's printed range is read with its unit and its decimal mark (round 30, H5). Hemoglobin 7.4 with
"13.5-17.5 g/dL" got range_status "", so no gate and no fallback, and every decimal-comma lab ("11,2") was the same,
so hemoglobin and TSH were never gated for metric users. A range that can't be read falls back to the gate lab's own.
Every lab is synthetic."""

import unittest

from test_coach import valid_plan
from test_lab_fallback import brief_with, lab, row
from vitruvian import brief, plan

RAISE = "Raise the intensity each session."


class PrintedWithItsUnitTest(unittest.TestCase):
    def test_each_form_is_read(self):
        for mid, value, unit, text, want in (
            ("hemoglobin", 7.4, "g/dL", "13.5-17.5 g/dL", "under"),
            ("hemoglobin", 7.4, "g/dL", "> 13.5 g/dL", "under"),
            ("hemoglobin", 7.4, "g/dL", "13,5-17,5", "under"),
            ("hemoglobin", 15.0, "g/dL", "13.5–17.5 g/dL", "in"),
            ("hemoglobin", 7.4, "g/dL", "135-175 g/L", "under"),
            ("hemoglobin", 15.0, "g/dL", "135-175 g/L", "in"),
            ("tsh", 14.2, "mIU/L", "0.45-4.5 mIU/L", "over"),
            ("tsh", 14.2, "mIU/L", "0,45-4,5", "over"),
        ):
            with self.subTest(text=text, value=value):
                b = brief_with(lab(mid, value, unit, lab_range=text))
                self.assertEqual(row(b, mid)["range_status"], want)
                self.assertEqual(row(b, mid)["range_source"], "lab")

    def test_a_value_written_with_a_comma(self):
        e = lab("hemoglobin", 11.2, "g/dL", lab_range="13,5-17,5", written="11,2")
        self.assertEqual((brief.range_status(e), brief.range_source(e)), ("under", "lab"))

    def test_the_gate_holds_the_intensity(self):
        # 9.4: under 8.0 is severe anemia, a stop since round 36 (test_lab_stops)
        b = brief_with(lab("hemoglobin", 9.4, "g/dL", lab_range="13.5-17.5 g/dL"))
        got = plan.check(valid_plan(b, habits=[RAISE]), b)
        self.assertTrue(any("hold the intensity" in r for r in got), got)


class UnreadableTest(unittest.TestCase):
    def test_a_range_that_cant_be_read_falls_back(self):
        e = lab("hemoglobin", 7.4, "g/dL", lab_range="13.5 to 17.5")
        self.assertEqual(brief.range_status(e), "under")
        self.assertEqual(brief.range_source(e), "fallback")


if __name__ == "__main__":
    unittest.main()
