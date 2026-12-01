"""D171, D173: the real print with the installed headless Chromium or Google Chrome. Not a mutant
suite: mutants never start a browser (tests/test_export.py uses a fake one). The engine lays out the
pages; this checks the browser prints them as laid out: page 1 the whole summary on one Letter
page under the plan's header, no page numbers (D195), a continued table at the top of its page."""

import atexit
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import helpers
import pdf_read
import scenarios
import test_export
from scenarios import d
from vitruvian import pdf_type, verbs_export


def browser_env(**more):
    """The environment of a browser a test runs itself: its TMPDIR a folder made where the engine makes its own scratch
    folder, so Chromium's socket fits however long the suite's TMPDIR is (D451); under one past 62 characters every
    real print test skipped, the browser judged unable to start. The folder goes when the test process ends."""
    made = verbs_export._scratch()
    os.rmdir(made)
    folder = tempfile.mkdtemp(prefix="vt-", dir=os.path.dirname(made))
    atexit.register(shutil.rmtree, folder, True)
    return {**os.environ, "TMPDIR": folder, **more}


def usable(found):
    """The browser, when it can start here. A CI runner whose kernel refuses Chromium its sandbox kills it before
    it reads a page, so these tests would have nothing to check; a dying pass runs again, as the engine runs it."""
    if not found:
        return None
    env = browser_env()
    for _ in range(verbs_export.TRIES):
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as work:
            argv = [found, *verbs_export.BROWSER_FLAGS, verbs_export.profile_flag(work), *verbs_export.MEASURE_FLAGS]
            try:
                run = subprocess.run(
                    [*argv, "about:blank"], capture_output=True, timeout=90, stdin=subprocess.DEVNULL, env=env
                )
            except subprocess.TimeoutExpired:
                # a browser that never ends its run (a profile that restores its last session, D466) can't print here
                # either: test_print_restore_policy fails for it, and these tests skip. Raised from here, it stopped
                # every module that imports this one before a single test ran
                return None
        if run.returncode == 0:
            return found
    return None


BROWSER = usable(verbs_export.browser({}))


def squash(text):
    """pdftotext drops a kerned space ("8s"): compare without spaces."""
    return "".join(text.split())


def real_print(home):
    out, code = helpers.run(home, "export-pdf", env=test_export.env(VITRUVIAN_BROWSERS=BROWSER))
    assert code == 0, out
    info = subprocess.run(["pdfinfo", out["pdf"]], capture_output=True, text=True).stdout
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    pages = [
        subprocess.run(
            ["pdftotext", "-f", str(n), "-l", str(n), "-layout", out["pdf"], "-"], capture_output=True, text=True
        ).stdout
        for n in range(1, count + 1)
    ]
    return out, info, pages


def raw_text(out):
    return subprocess.run(["pdftotext", "-raw", out["pdf"], "-"], capture_output=True, text=True).stdout


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdfinfo"), "needs Chromium or Chrome")
class RealPrintTest(unittest.TestCase):
    def test_a_letter_pdf_with_the_markdowns_numbers(self):
        home = test_export.sample_home()
        text = test_export.markdown(home)
        out, info, pages = real_print(home)
        self.assertIn("612 x 792 pts (letter)", info)
        # in reading order: a cell that wraps keeps its lines together (round 34: no cell is ever cut)
        everything = squash(raw_text(out))
        for row in test_export.md_rows(text):
            for cell in row:
                self.assertIn(squash(cell), everything)
        self.assertNotIn("Print→SaveasPDF", everything)
        self.assertFalse(os.path.exists(out["pdf"] + ".argv"))

    def test_the_overflow_sample_prints_every_cell_in_order(self):
        """The summary, then the history, in one flow (round 34): every cell printed whole, the summary first."""
        home = test_export.overflow_home()
        text = test_export.markdown(home)
        out, _, _ = real_print(home)
        everything = squash(raw_text(out))
        for row in test_export.md_rows(text):
            for cell in row:
                self.assertIn(squash(cell), everything)
        self.assertLess(everything.find("LABS"), everything.find("TAPE"))

    def test_the_browser_keeps_the_engines_pages(self):
        home = helpers.new_home()
        labs = []
        for mid in (
            "ldl_c",
            "hdl_c",
            "apob",
            "triglycerides",
            "total_cholesterol",
            "non_hdl_c",
            "hba1c",
            "tsh",
            "ferritin",
        ):
            labs += [helpers.entry(mid, 50 + n, d(7 * n + 1), "document", unit="mg/dL") for n in range(5)]
        tape = [helpers.entry("waist", 100.0 - n, d(14 * n + 1)) for n in range(8)]
        helpers.write_index(home, scenarios.height_only() + labs + tape)
        engine = test_export.pages_of(home)
        _, _, pages = real_print(home)
        self.assertEqual(len(pages), len(engine))
        cont = next(n for n, p in enumerate(engine) if "Lab history (continued)" in p[0])
        self.assertTrue(squash(pages[cont]).casefold().startswith("labhistory(continued)"))


# the Letter page's margins, in points
MARGIN = 36


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class FamilyHeaderTest(unittest.TestCase):
    """D195: the record's PDF takes the plan's header, the brand line, the heading and the date over a heavy
    rule, and has no page numbers, so the two read as one family. Its content stays as it was."""

    @classmethod
    def setUpClass(cls):
        out, _, cls.pages = real_print(test_export.sample_home())
        cls.pdf = out["pdf"]
        cls.lines = pdf_read.lines(cls.pdf)
        cls.first = [line for line in cls.lines if line.page == 1]

    def test_the_brand_line_first_with_the_mark_in_the_accent(self):
        brand = self.first[0]
        self.assertEqual(brand.text, "VITRUVIAN")
        page = pdf_read.Raster(self.pdf)
        word = brand.words[0]
        mark = page.ink_box(MARGIN - 2, word.y0 - 4, word.x0 - 0.5, word.y1 + 4, dark=pdf_read.WHITE)
        self.assertIsNotNone(mark)
        self.assertAlmostEqual(mark.x0, MARGIN, delta=0.5)
        darkest = min((c for _, _, c in page.inked(word.x0, word.y0, word.x1, word.y1)), key=sum)
        accent = tuple(int(pdf_type.ACCENT[n : n + 2], 16) for n in (1, 3, 5))
        self.assertLessEqual(max(abs(a - b) for a, b in zip(darkest, accent, strict=True)), 14, darkest)

    def test_the_heading_and_the_date_on_its_baseline_on_the_right(self):
        top = self.first[1]
        self.assertEqual(top.text, "Your record Oct 30, 2026")
        self.assertAlmostEqual(top.words[0].x0, MARGIN, delta=0.6)
        self.assertAlmostEqual(top.words[-1].x1, 612 - MARGIN, delta=0.5)
        self.assertEqual(sum("2026" in line.text for line in self.first), 1)

    def test_a_heavy_rule_under_it(self):
        top, under = self.first[1], self.first[2]
        rules = [r for r in pdf_read.rules(self.pdf, 1, MARGIN + 1, 612 - MARGIN - 1) if top.y1 < r.top < under.y0]
        self.assertEqual(len(rules), 1, rules)
        self.assertAlmostEqual(rules[0].thickness, 1.25, delta=0.15)
        self.assertLess(max(rules[0].color), 40)

    def test_no_page_numbers(self):
        self.assertGreater(len(self.pages), 1)
        for line in self.lines:
            self.assertNotRegex(line.text, r"Page \d+ of \d+", line)
