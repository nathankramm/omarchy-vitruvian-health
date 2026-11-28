"""The record's PDF is on A4 for a metric person (round 35, F-6): it was always US Letter. Both sheets hold the same
540 x 720 pt box the fixed heights are drawn in (D173), so no row moves and the pages break where they did."""

import re
import subprocess
import unittest

import helpers
import test_export
import test_export_pdf
from vitruvian import export

# a locale that prints on A4, so a metric record is on A4 (helpers.run's own LANG is en_US, which prints on Letter)
A4_LANG = {"LANG": "en_GB.UTF-8"}


def sheet(home, units_flag, lang=None):
    env = test_export.env(**(lang if lang is not None else A4_LANG if units_flag == "metric" else {}))
    out, code = helpers.run(home, "--units", units_flag, "export-pdf", env=env)
    assert code == 0, out
    with open(out["pdf"], encoding="utf-8") as f:
        return re.search(r"@page \{[^}]*\}", f.read()).group(0)


class SheetTest(unittest.TestCase):
    def test_metric_is_a4_and_us_is_letter(self):
        home = test_export.sample_home()
        self.assertIn("size: A4", sheet(home, "metric"))
        self.assertIn("size: Letter", sheet(home, "us"))

    def test_the_paper_is_the_locales(self):
        """Round 40, F-5: Canada, Mexico, Chile and the Philippines are metric and print on Letter; their record PDF
        came out A4, as did a US person's who chose metric. The locale's own paper wins (LC_ALL, LC_PAPER, LANG)."""
        home = test_export.sample_home()
        for lang, size in (
            ({"LANG": "es_MX.UTF-8"}, "Letter"),
            ({"LANG": "en_US.UTF-8"}, "Letter"),
            ({"LANG": "en_GB.UTF-8", "LC_PAPER": "en_CA.UTF-8"}, "Letter"),
            ({"LANG": "de_DE.UTF-8"}, "A4"),
        ):
            with self.subTest(lang=lang):
                self.assertIn(f"size: {size}", sheet(home, "metric", lang))
        self.assertEqual(export.paper({}, "metric"), "A4")
        self.assertEqual(export.paper({"LANG": "C.UTF-8"}, "us"), "Letter")

    def test_the_same_box_on_both(self):
        letter_w, letter_h, a4_w, a4_h = 612, 792, 595.28, 841.89
        self.assertEqual(letter_w - 2 * 36, round(a4_w - 2 * 27.64))
        self.assertEqual(letter_h - 2 * 36, round(a4_h - 2 * 60.95))
        self.assertIn("A4", export.SHEETS)


@unittest.skipUnless(test_export_pdf.BROWSER and test_export_pdf.shutil.which("pdfinfo"), "needs Chromium and poppler")
class PrintTest(unittest.TestCase):
    def test_a_metric_print_is_a4_with_the_letter_pages(self):
        home = test_export.sample_home()
        runs = {}
        for flag in ("metric", "us"):
            out, code = helpers.run(
                home,
                "--units",
                flag,
                "export-pdf",
                env=test_export.env(
                    VITRUVIAN_BROWSERS=test_export_pdf.BROWSER, **(A4_LANG if flag == "metric" else {})
                ),
            )
            self.assertEqual(code, 0, out)
            info = subprocess.run(["pdfinfo", out["pdf"]], capture_output=True, text=True).stdout
            runs[flag] = info
        self.assertIn("(A4)", runs["metric"])
        self.assertIn("(letter)", runs["us"])
        pages = [re.search(r"^Pages:\s+(\d+)", runs[f], re.M).group(1) for f in ("metric", "us")]
        self.assertEqual(pages[0], pages[1])


if __name__ == "__main__":
    unittest.main()
