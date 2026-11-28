"""A lab's printed range is read in every form a report prints it (round 35, A-4): "13.5—17.5" with an em dash, and
".4-4.0" or "0.4-4." with a bare decimal, were shown on Health and never read, so the hemoglobin and TSH gates fell back
to Vitruvian's own range without a word. Every lab is synthetic."""

import unittest

from test_lab_fallback import lab
from vitruvian import brief


class DashAndDecimalTest(unittest.TestCase):
    def test_each_form_is_the_lab_s(self):
        for mid, value, unit, text, want in (
            ("hemoglobin", 13.2, "g/dL", "13.5—17.5", "under"),
            ("hemoglobin", 15.0, "g/dL", "13.5 — 17.5 g/dL", "in"),
            ("hemoglobin", 13.2, "g/dL", "13.5−17.5", "under"),
            ("tsh", 4.2, "mIU/L", ".4-4.0", "over"),
            ("tsh", 4.2, "mIU/L", "0.4-4.", "over"),
            ("tsh", 0.3, "mIU/L", ".4—4.0", "under"),
            ("hemoglobin", 13.2, "g/dL", "> 13.", "in"),
        ):
            with self.subTest(text=text):
                e = lab(mid, value, unit, lab_range=text)
                self.assertEqual((brief.range_status(e), brief.range_source(e)), (want, "lab"))


if __name__ == "__main__":
    unittest.main()
