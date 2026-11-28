"""D188, D199: the plan's first pass. The browser measures the page's content and the engine makes the page that
tall, so the plan prints on one page; past TALLEST_PT, pages that tall, which the browser breaks between blocks.
A fake browser stands in; tests/test_plan_pdf_print.py checks the real print."""

import os
import re
import tempfile
import unittest

import test_export
from test_plan_pdf import cut_sample_home, printed, sample_home
from vitruvian import pdf_pages, plan_export, verbs_export


class ReadTest(unittest.TestCase):
    def test_the_contents_height(self):
        self.assertEqual(pdf_pages.read('<html><body data-height="1287">'), 1287)
        self.assertEqual(pdf_pages.read('<body class="x" data-height="1286.5">'), 1286.5)

    def test_nothing_measured_is_none(self):
        for dom in (None, "", "<body>", '<body data-height="0">', '<body data-height="-3">', '<body data-height="x">'):
            self.assertIsNone(pdf_pages.read(dom), dom)


class PageHeightTest(unittest.TestCase):
    def test_the_content_with_the_margins(self):
        self.assertEqual(plan_export.page_height(1287), 24 + 1287 * 0.75 + 25.5)

    def test_a_part_pixel_rounds_up(self):
        """Lines sit on whole pixels (D188); a part pixel more never leaves the last line off the page."""
        self.assertEqual(plan_export.page_height(1286.2), plan_export.page_height(1287))

    def test_at_most_what_a_viewer_shows(self):
        self.assertEqual(plan_export.TALLEST_PT, 14000)
        self.assertEqual(plan_export.page_height(18601), plan_export.page_height(10**6))
        self.assertEqual(plan_export.page_height(10**6), 14000)
        self.assertLess(plan_export.page_height(18500), 14000)

    def test_no_measure_a_phone_tall_page(self):
        self.assertEqual(plan_export.page_height(None), 660)


def sections(page):
    return re.findall(r'<(header|section) class="block ?([a-z ]*)">', page)


class LayoutTest(unittest.TestCase):
    """The page the print gets from the measured height, through the fake browser."""

    def test_blocks_in_the_tabs_order(self):
        page = printed(cut_sample_home())
        self.assertEqual([kind for kind, _ in sections(page)], ["header"] + ["section"] * 5)
        # Vitruvian's own lines first, then the agent's (round 40, H2)
        kinds = ["vitruvian", "day", "day", "day", "closing"]
        self.assertEqual([cls.split()[0] for tag, cls in sections(page)[1:]], kinds)

    def test_the_measure_makes_the_page_that_tall(self):
        page = printed(sample_home(), FAKE_BROWSER_HEIGHT="1287")
        self.assertIn("@page { size: 306pt 1014.75pt; margin: 24pt 22.5pt 25.5pt; }", page)
        self.assertNotIn("<script", page)

    def test_without_a_measure_the_browser_breaks_the_pages(self):
        """Pages a phone tall, each block whole where it fits (D188)."""
        page = printed(sample_home())
        self.assertIn("@page { size: 306pt 660pt;", page)
        self.assertIn(".block { break-inside: avoid; display: flow-root; }", page)

    def test_the_engine_breaks_no_page(self):
        """D199 supersedes D189's breaks: no day in pieces, no continued label, no forced break."""
        page = printed(sample_home(), FAKE_BROWSER_HEIGHT="1287")
        for gone in ("continued", "<template>", "break-before", "block.top", 'block day top"'):
            self.assertNotIn(gone, page)
        self.assertEqual(page.count('<section class="block day">'), 3)

    def test_no_divider_between_blocks(self):
        """D195: a band opens a day, a heavy rule the closing block; no border but the fallback's print line."""
        style = printed(sample_home()).split("</style>", 1)[0]
        self.assertEqual(
            re.findall(r"[^\n]*border[^\n]*", style),
            ["p.print { border: 1px solid #d4d4d4; padding: 8px; margin-bottom: 8px; }"],
        )


class CrashTest(unittest.TestCase):
    """A headless browser now and then dies by a signal on a busy machine: a run it didn't finish runs again."""

    def crashes(self):
        return os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "crash")

    def test_a_crashed_first_pass_runs_again(self):
        """Its height still sizes the page: without it the page would be a phone tall."""
        crash = self.crashes()
        page = printed(sample_home(), FAKE_BROWSER_HEIGHT="1287", FAKE_BROWSER_CRASHES=crash)
        self.assertTrue(os.path.exists(crash + ".measure"))
        self.assertIn("@page { size: 306pt 1014.75pt;", page)

    def test_a_crashed_print_runs_again(self):
        crash = self.crashes()
        out, code = test_export.helpers.run(sample_home(), "plan-pdf", env=test_export.env(FAKE_BROWSER_CRASHES=crash))
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(crash + ".print"))
        self.assertTrue(os.path.isfile(out["pdf"]))

    def test_once_more_and_no_more(self):
        self.assertEqual(verbs_export.TRIES, 2)


class MeasureTest(unittest.TestCase):
    """The first pass sees what the print sees: the same page with the measure, the same fonts and flags."""

    def test_it_measures_the_bodys_height(self):
        self.assertIn(
            'document.body.setAttribute("data-height", document.body.getBoundingClientRect().height);',
            pdf_pages.MEASURE,
        )

    @classmethod
    def setUpClass(cls):
        cls.dumps = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "measure.html")
        home = sample_home()
        cls.page = printed(home, FAKE_BROWSER_DUMPS=cls.dumps, FAKE_BROWSER_ENV="1")
        with open(cls.dumps, encoding="utf-8") as f:
            cls.measured = f.read()
        with open(cls.dumps + ".argv", encoding="utf-8") as f:
            cls.argv = f.read().split("\n")
        with open(cls.dumps + ".env", encoding="utf-8") as f:
            cls.env = f.read().strip()

    def test_the_same_page_with_the_measure(self):
        self.assertEqual(self.measured.replace(pdf_pages.MEASURE, ""), self.page)
        self.assertIn(pdf_pages.MEASURE + "</body>", self.measured)

    def test_it_measures_with_the_bundled_faces_loaded_at_once(self):
        """A face from the style sheet loads in its own time, and the dump can come first: the measure turns the
        page's own faces into FontFaces from their bytes, and reports nothing unless both are loaded."""
        self.assertIn("new FontFace(family, bytes,", pdf_pages.MEASURE)
        self.assertIn("document.fonts.add(face);", pdf_pages.MEASURE)
        self.assertIn('faces.some(function (face) { return face.status !== "loaded"; })) return;', pdf_pages.MEASURE)
        self.assertEqual(verbs_export.MEASURE_FLAGS, ("--dump-dom",))
        self.assertIn("--dump-dom", self.argv)

    def test_the_prints_flags_and_fonts(self):
        for flag in verbs_export.BROWSER_FLAGS:
            self.assertIn(flag, self.argv)
        self.assertTrue(self.env.endswith("/fonts.conf"), self.env)

    def test_the_record_is_never_measured(self):
        home = sample_home()
        dumps = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "measure.html")
        out, code = test_export.helpers.run(home, "export-pdf", env=test_export.env(FAKE_BROWSER_DUMPS=dumps))
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(dumps))


if __name__ == "__main__":
    unittest.main()
