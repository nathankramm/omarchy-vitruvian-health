"""D459: the print face's widths (python/vitruvian/face_widths.py), so the record PDF can tell where a piece of a line
fits whole. Made by tools/print_widths.py from the bundled faces as the printing browser lays them out: each
character's advance and each pair's kerning that widens it, so a width reckoned from them is never less than the
print's."""

import os
import sys
import unittest

from test_export_pdf import BROWSER
from vitruvian import face_widths, pdf_type

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import print_widths  # noqa: E402


class WidthTest(unittest.TestCase):
    def test_each_look_measures_every_character(self):
        for look, table in face_widths.ADVANCE.items():
            with self.subTest(look=look):
                self.assertEqual(len(table), len(face_widths.MEASURED))
        self.assertEqual(set(face_widths.KERN), set(face_widths.ADVANCE))

    def test_an_unmeasured_character_counts_wider_than_any_measured(self):
        widest = max(max(t) for t in face_widths.ADVANCE.values())
        self.assertGreater(pdf_type.UNMEASURED, widest)
        self.assertGreater(pdf_type.width("中", "regular", 11), pdf_type.width("W", "bold", 11))

    def test_a_word_joiner_has_no_width(self):
        self.assertEqual(pdf_type.width("⁠", "label", 11), 0)
        self.assertEqual(pdf_type.width("7–⁠9", "regular", 11), pdf_type.width("7–9", "regular", 11))

    def test_a_pair_that_widens_counts(self):
        """ "heart" printed 0.24 pt wider than its advances: the face kerns "r" and "t" apart."""
        self.assertGreater(face_widths.KERN["label"][("r", "t")], 0)
        apart = pdf_type.width("r", "label", 11) + pdf_type.width("t", "label", 11)
        self.assertGreater(pdf_type.width("rt", "label", 11), apart)

    def test_the_width_grows_with_the_size(self):
        self.assertAlmostEqual(
            pdf_type.width("44 mL/kg/min", "bold", 22), 2 * pdf_type.width("44 mL/kg/min", "bold", 11)
        )


@unittest.skipUnless(BROWSER, "needs Chromium or Chrome")
class FaceTest(unittest.TestCase):
    def test_the_table_is_the_faces_own(self):
        """tools/print_widths.py measures the faces again: face_widths.py is what it would write."""
        with open(print_widths.MODULE, encoding="utf-8") as f:
            self.assertEqual(f.read(), print_widths.module(*print_widths.tables()))


if __name__ == "__main__":
    unittest.main()
