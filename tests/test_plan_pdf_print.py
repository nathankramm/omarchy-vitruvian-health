"""D182: the plan through the installed headless Chromium or Google Chrome. Not a mutant suite: mutants
never start a browser (tests/test_plan_pdf.py uses a fake one). It checks the page the phone and the
printer get: half a Letter sheet wide, one page as tall as the plan (D199), nothing cut, and what each
line does (D185), read back from the PDF by tools/plan_pdf_check.py."""

import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
import pdf_read
import test_export
import test_plan_pdf
from test_export_pdf import BROWSER, browser_env, squash
from test_plan_pdf import card_plan, keep, sample_home, with_a_note
from vitruvian import pdf_pages, pdf_type, plan_export, verbs_export

# its hand-made plans show as saved, never held to the check again (test_plan_pdf)
setUpModule, tearDownModule = test_plan_pdf.setUpModule, test_plan_pdf.tearDownModule


def real_print(home):
    out, code = helpers.run(home, "plan-pdf", env=test_export.env(VITRUVIAN_BROWSERS=BROWSER))
    assert code == 0, out
    info = subprocess.run(["pdfinfo", out["pdf"]], capture_output=True, text=True).stdout
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    pages = [
        subprocess.run(
            ["pdftotext", "-f", str(n), "-l", str(n), out["pdf"], "-"], capture_output=True, text=True
        ).stdout
        for n in range(1, count + 1)
    ]
    return out, info, pages


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdfinfo"), "needs Chromium or Chrome")
class RealPrintTest(unittest.TestCase):
    def test_one_page_half_a_letter_sheet_wide(self):
        _, info, pages = real_print(sample_home())
        self.assertRegex(info, r"Page size:\s+306 x \d+")
        self.assertEqual(len(pages), 1)

    def test_the_whole_plan_is_on_the_pages(self):
        home = sample_home()
        out, _, pages = real_print(home)
        # by place: pdftotext's own order reads a right-aligned dose and a band's label apart (D195)
        everything = squash("".join(line.text for line in pdf_read.lines(out["pdf"])))
        p = card_plan(home)
        self.assertTrue(everything.startswith(squash("VITRUVIAN Training plan Oct 30, 2026")), everything[:60])
        for line in [*p["progression"], p["food"], *p["habits"]]:
            # a progression line's kind prints in its column, without its colon (D195)
            self.assertIn(squash(line.replace(": ", " ", 1) if line in p["progression"] else line), everything)
        for n, session in enumerate(p["sessions"], 1):
            band = " ".join(plan_export.day_parts(n, session["name"]))
            self.assertIn(squash(band).casefold(), everything.casefold())
            for ex in session["exercises"]:
                for part in ex["prescription"].split(" · "):
                    self.assertIn(squash(part), everything)

    def test_an_exercise_is_whole_on_its_page(self):
        home = sample_home()
        _, _, pages = real_print(home)
        for session in card_plan(home)["sessions"]:
            for ex in session["exercises"]:
                lines = squash(ex["name"]), *(squash(part) for part in ex["prescription"].split(" · "))
                self.assertTrue(any(all(t in squash(page) for t in lines) for page in pages), ex["name"])

    def test_a_doctor_line_prints_word_for_word(self):
        home = with_a_note(sample_home())
        _, _, pages = real_print(home)
        everything = squash("".join(pages))
        for line in card_plan(home)["health_notes"]:
            self.assertIn(squash(line), everything)

    def test_no_print_line_and_no_trace_of_the_fake(self):
        out, _, pages = real_print(sample_home())
        self.assertNotIn("SaveasPDF", squash("".join(pages)))
        self.assertFalse(os.path.exists(out["pdf"] + ".argv"))


LEFT = plan_export.SIDE_PT  # the page's left margin, in points


RIGHT = 306 - LEFT  # the column's right edge, in points
# where an exercise's row starts its name and the lines under it, past the number's column, and where a
# progression line starts beside its kind (D195)
ROW_TEXT = 24 * pdf_type.PX
KIND_TEXT = (77 + 11) * pdf_type.PX
BAND_TEXT = 14 * pdf_type.PX
# Vitruvian's own block: its lines 12 px in, past its 3 px edge (round 40, H2)
OWN_TEXT = 12 * pdf_type.PX
CLOSING = ("PROGRESSION", "HABITS", "FOOD")
WALK = "Walk ten minutes after each meal so your daily steps climb toward the goal"


def printed_pages(home):
    """(pdf, pages, lines): the real print and its lines."""
    out, _, pages = real_print(home)
    return out["pdf"], len(pages), pdf_read.lines(out["pdf"])


def tools_sample():
    sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
    return sample


def measured_page(home):
    """The page the engine prints for this home, made from a real first pass on a machine with no fonts:
    (its HTML, the content's height the browser measured)."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    measure = os.path.join(folder, "measure.html")
    helpers.run(home, "plan-pdf", env=test_export.env(FAKE_BROWSER_DUMPS=measure))
    flags = [*verbs_export.BROWSER_FLAGS, f"--user-data-dir={os.path.join(folder, 'profile')}"]
    argv = [BROWSER, *flags, *verbs_export.MEASURE_FLAGS, "file://" + measure]
    # a pass the browser itself dies in runs again, as the engine runs it (verbs_export._run): on a busy machine the
    # first pass came back empty (round 52, CI's shard on 4 CPUs)
    done = verbs_export._run(argv, browser_env(**isolated()))
    content = pdf_pages.read(done.stdout)
    assert content, f"the browser measured nothing: exit {done.returncode}, {done.stderr[-600:]}"
    out = helpers.run(home, "plan-pdf", env=test_export.env(FAKE_BROWSER_HEIGHT=str(content)))[0]
    with open(out["pdf"], encoding="utf-8") as f:
        return f.read(), content


def print_directly(page):
    """`page` printed by the browser told directly to see no fonts, nothing of the engine between: the PDF."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    html_page, pdf = os.path.join(folder, "page.html"), os.path.join(folder, "direct.pdf")
    with open(html_page, "w", encoding="utf-8") as f:
        f.write(page)
    flags = [*verbs_export.BROWSER_FLAGS, f"--user-data-dir={os.path.join(folder, 'profile')}"]
    argv = [BROWSER, *flags, f"--print-to-pdf={pdf}", "file://" + html_page]
    done = verbs_export._run(argv, browser_env(**isolated()))
    assert done.returncode == 0, f"the browser printed nothing: exit {done.returncode}, {done.stderr[-600:]}"
    return pdf


def page_sizes(pdf):
    """Each page's height in points."""
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", "100000", pdf], capture_output=True, text=True).stdout
    return [float(h) for h in re.findall(r"^Page\s+\d+ size:\s+[\d.]+ x ([\d.]+)", info, re.M)]


def one_day_of_two(home):
    """The shortest plan a day can make: two exercises, with no habits."""
    keep(home, sessions=[{"name": "Day 1: upper body", "exercises": card_days(home)[0]["exercises"][:2]}], habits=[])
    return home


def nine_days(home):
    """The sample's three days three times over."""
    days = card_days(home) * 3
    named = [{**day, "name": f"Day {n}: {day['name'].split(': ', 1)[-1]}"} for n, day in enumerate(days, 1)]
    keep(home, sessions=named)
    return home


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdfinfo"), "needs Chromium and poppler")
class OnePageTest(unittest.TestCase):
    """D199: the plan prints on one page 306 pt wide, as tall as its content and its margins: the same page 1 pt
    shorter spills onto a second. Past what a PDF viewer shows, pages that tall at most, broken between days."""

    def test_the_sample_prints_on_one_page(self):
        for home in (sample_home(), tools_sample()):
            self.assertEqual(printed_pages(home)[1], 1, home)

    def test_as_tall_as_its_content(self):
        """The sample, the shortest plan a day makes and nine days: one page each, its height the measure's
        within 1 pt, and 1 pt shorter it spills."""
        for home in (sample_home(), one_day_of_two(sample_home()), nine_days(sample_home())):
            page, content = measured_page(home)
            height = plan_export.page_height(content)
            self.assertIn(f"@page {{ size: 306pt {height:g}pt;", page)
            [printed] = page_sizes(print_directly(page))
            self.assertAlmostEqual(printed, height, delta=1)
            shorter = page.replace(f"306pt {height:g}pt;", f"306pt {height - 1:g}pt;", 1)
            self.assertEqual(len(page_sizes(print_directly(shorter))), 2, home)
            # the verb's own print: the same one page
            [own] = page_sizes(real_print(home)[0]["pdf"])
            self.assertAlmostEqual(own, height, delta=1)

    def test_a_plan_taller_than_a_viewer_shows_breaks_between_days(self):
        """No real plan comes near 14,000 pt; eighty days of five exercises do. Pages that tall at most, each
        but the first starting with a day's band at its top margin, and no exercise across two."""
        home = sample_home()
        day = card_days(home)[0]
        keep(home, sessions=[{**day, "name": f"Day {n}: upper body"} for n in range(1, 81)])
        out, _, pages = real_print(home)
        sizes = page_sizes(out["pdf"])
        self.assertGreater(len(sizes), 1)
        self.assertLessEqual(max(sizes), plan_export.TALLEST_PT + 0.5)
        found = pdf_read.lines(out["pdf"])
        for n in range(2, len(sizes) + 1):
            first = next(line for line in found if line.page == n)
            self.assertTrue(first.text.startswith("DAY "), (n, first.text))
            # the band's tint starts at the top margin: a block keeps no space above it at a page's top
            page = pdf_read.Raster(out["pdf"], n, scale=2)
            x = int((RIGHT - 3) * page.scale)
            top = next(y for y in range(page.height) if min(page.rgb(x, y)) < pdf_read.WHITE)
            self.assertAlmostEqual(top / page.scale, plan_export.TOP_PT, delta=0.75, msg=n)
        self.assertEqual(line_check(home)["bad_breaks"], "0")


# a word's box is the face's ascent and descent: this many times its size
FACE_HEIGHT = 1.2109375


def sizes_of(found):
    """Each line's type sizes, from its words' boxes, to a quarter point."""
    return {round((w.y1 - w.y0) / FACE_HEIGHT * 4) / 4 for line in found for w in line.words}


def gap_above(found, n):
    """The space between line n and the line before it, on one page; None at a page's top."""
    if n == 0 or found[n - 1].page != found[n].page:
        return None
    return found[n].y0 - found[n - 1].y1


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium and pdftotext")
class GridTest(unittest.TestCase):
    """D188: one grid. Every line on the same left edge, or an exercise's row's past its number (D195), and the
    same space between exercises and between the closing sections."""

    @classmethod
    def setUpClass(cls):
        cls.home = with_a_note(sample_home())
        keep(cls.home, habits=[WALK, "Protein at every meal"])
        cls.plan = card_plan(cls.home)
        _, cls.pages, cls.lines = printed_pages(cls.home)
        cls.texts = [squash(line.text) for line in cls.lines]

    def numbered(self):
        """The line that starts each exercise's row: its number at the left edge (D195)."""
        return [n for n, line in enumerate(self.lines) if line.words[0].text.isdigit() and line.x0 < LEFT + 2]

    def test_every_line_on_one_left_edge(self):
        """But the brand line, which the mark starts, a habit's wrapped line, which hangs under its text, and an
        exercise's row past its number, which all start on one edge of their own (D195)."""
        hanging = {n + 1 for n, line in enumerate(self.lines) if line.words[0].text == "\u2022"}
        hanging = {n for n in hanging if n < len(self.lines) and self.lines[n].words[0].text != "\u2022"}
        rows = {n for n, line in enumerate(self.lines) if abs(line.x0 - LEFT - ROW_TEXT) < 0.5}
        self.assertGreater(len(rows), 10)
        # a progression line's wrapped lines start beside its kind (D195)
        rows |= {n for n, line in enumerate(self.lines) if abs(line.x0 - LEFT - KIND_TEXT) < 0.5}
        # a day's band starts its text past the accent's edge (D195), and Vitruvian's own block past its own (round 40)
        rows |= {n for n, line in enumerate(self.lines) if line.text.startswith("DAY ")}
        rows |= {n for n, line in enumerate(self.lines) if abs(line.x0 - LEFT - BAND_TEXT) < 0.5}
        rows |= {n for n, line in enumerate(self.lines) if abs(line.x0 - LEFT - OWN_TEXT) < 0.5}
        for n, line in enumerate(self.lines):
            if n in hanging or n in rows or self.texts[n] == "VITRUVIAN":
                continue
            self.assertAlmostEqual(line.x0, LEFT, delta=0.5, msg=line)

    def test_the_same_space_between_exercises(self):
        """Above a day's first exercise is its label: that space is a label's (D189)."""
        gaps = [gap_above(self.lines, n) for n in self.numbered() if not self.lines[n - 1].text.startswith("DAY")]
        gaps = [gap for gap in gaps if gap is not None]
        self.assertGreater(len(gaps), 5)
        self.assertLess(max(gaps) - min(gaps), 0.6, sorted(gaps))

    def test_the_same_space_between_the_closing_sections(self):
        gaps = [gap_above(self.lines, self.texts.index(label)) for label in ("HABITS", "FOOD")]
        self.assertLess(abs(gaps[0] - gaps[1]), 0.6, gaps)


@unittest.skipUnless(BROWSER, "needs Chromium or Chrome")
class MeasureUnderLoadTest(unittest.TestCase):
    """D188: the first pass measures the print's type every time, even on a busy machine. Twelve passes, six
    at once, all report and all agree; a pass the browser itself dies in runs again, as the engine runs it."""

    def test_every_pass_reports_the_same_height(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        measure = os.path.join(folder, "measure.html")
        helpers.run(sample_home(), "plan-pdf", env=test_export.env(FAKE_BROWSER_DUMPS=measure))
        conf = os.path.join(folder, "fonts.conf")
        with open(conf, "w", encoding="utf-8") as f:
            f.write(verbs_export.NO_SYSTEM_FONTS)
        env = browser_env(FONTCONFIG_FILE=conf)

        def one(n):
            profile = f"--user-data-dir={os.path.join(folder, f'profile{n}')}"
            argv = [BROWSER, *verbs_export.BROWSER_FLAGS, profile, *verbs_export.MEASURE_FLAGS, "file://" + measure]
            # a pass the browser itself dies in runs again, as the engine runs it (verbs_export.TRIES)
            for _ in range(verbs_export.TRIES):
                dom = subprocess.run(
                    argv, capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL, env=env
                )
                if dom.returncode >= 0:
                    break
            return pdf_pages.read(dom.stdout), (BROWSER, dom.returncode, len(dom.stdout), dom.stderr[-1500:])

        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            runs = list(pool.map(one, range(12)))
        got = [sizes for sizes, _ in runs]
        # a pass that left no height says why: the browser, its exit, how much page it dumped, its last words
        self.assertNotIn(None, got, next((why for sizes, why in runs if sizes is None), None))
        self.assertEqual(len(set(got)), 1, got)


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium and pdftotext")
class LongDayLabelTest(unittest.TestCase):
    """D188, D195: a day's minutes stay whole, "about 56 min", never "about" / "56 min": on the right of the band's
    first line, the title wrapping beside them."""

    def test_the_minutes_stay_together_at_every_length(self):
        home = sample_home()
        exercises = card_days(home)[0]["exercises"][:1]
        words = "hips thighs calves glutes and an easy bike ride to finish the week".split()
        days = [{"name": f"Day {n}: " + " ".join(words[:n]), "exercises": exercises} for n in range(2, len(words))]
        keep(home, sessions=days)
        texts = [squash(line.text) for line in printed_pages(home)[2]]
        labels = [n for n, text in enumerate(texts) if text.startswith("DAY")]
        self.assertGreater(len(labels), 8)
        for n in labels:
            self.assertRegex(texts[n], r"about\d+min$", texts[n])
        self.assertFalse([text for text in texts if text.endswith("about")])


def line_check(home):
    """tools/plan_pdf_check.py's verdict on this home's real print, as a dict of its counts."""
    out, _, _ = real_print(home)
    plan = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "plan.json")
    with open(plan, "w", encoding="utf-8") as f:
        json.dump(card_plan(home), f)
    tool = os.path.join(helpers.REPO, "tools", "plan_pdf_check.py")
    done = subprocess.run([sys.executable, "-B", tool, out["pdf"], plan], check=True, capture_output=True, text=True)
    return dict(line.split("=", 1) for line in done.stdout.splitlines() if not line.startswith("broken="))


def check_tool():
    spec = importlib.util.spec_from_file_location(
        "plan_pdf_check", os.path.join(helpers.REPO, "tools", "plan_pdf_check.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rows(*pages):
    """pdftotext's lines, page by page, as tools/plan_pdf_check.py reads them."""
    return [
        {"page": n, "top": 0, "bottom": 0, "words": text.split()} for n, page in enumerate(pages, 1) for text in page
    ]


NAMES = ("Squat", "Lunge", "Bridge", "Step-up", "Calf raise")
TWO_PAGES = {
    "sessions": [{"name": "Day 1: legs", "exercises": [{"name": n, "prescription": "3 × 10 reps"} for n in NAMES]}]
}


class BreakCheckTest(unittest.TestCase):
    """D189, D199: tools/plan_pdf_check.py finds each day and exercise in order, and a break inside an exercise or
    after a day's label, where a plan past TALLEST_PT breaks. No browser: lines as pdftotext gives them."""

    @classmethod
    def setUpClass(cls):
        cls.tool = check_tool()

    def breaks(self, *pages):
        return self.tool.bad_breaks(self.tool.Stream(rows(*pages)), TWO_PAGES)

    def exercises(self, *names):
        """Each exercise as it prints (D195): its name with its dose on the right of the line."""
        return [f"{name} 3 × 10 reps" for name in names]

    def test_between_exercises(self):
        first = ["DAY 1 Legs about 30 min", *self.exercises(*NAMES[:4])]
        self.assertEqual(self.breaks(first, self.exercises(NAMES[4])), [])

    def test_inside_an_exercise(self):
        dose = "3 × 8 reps · rest 90 s"
        plan = {"sessions": [{"name": "Day 1: legs", "exercises": [{"name": n, "prescription": dose} for n in NAMES]}]}
        rows_of = [line for name in NAMES for line in (f"{name} 3 × 8 reps", "rest 90 s")]
        first = ["DAY 1 Legs about 30 min", *rows_of[:5]]
        self.assertEqual(
            self.tool.bad_breaks(self.tool.Stream(rows(first, rows_of[5:])), plan), ["inside an exercise: Bridge"]
        )

    def test_a_missing_exercise(self):
        first = ["DAY 1 Legs about 30 min", *self.exercises(*NAMES[:3])]
        self.assertEqual(self.breaks(first), ["not found: Step-up"])

    def test_a_dose_with_a_load(self):
        """The work on the name's line and the load, rest and reserve under it, with no dot between the two
        lines (D195)."""
        dose = "3 × 8–12 reps · the 26 lb kettlebell · rest 90 s · 3 reps in reserve"
        plan = {"sessions": [{"name": "Day 1: legs", "exercises": [{"name": n, "prescription": dose} for n in NAMES]}]}
        lines = [
            line
            for name in NAMES
            for line in (f"{name} 3 × 8–12 reps", "the 26 lb kettlebell · rest 90 s · 3 reps in reserve")
        ]
        first = ["DAY 1 Legs about 30 min", *lines[:4]]
        self.assertEqual(self.tool.bad_breaks(self.tool.Stream(rows(first, lines[4:])), plan), [])

    def test_a_name_that_wraps_around_its_dose(self):
        """A long name's first line ends where the dose starts; its rest comes on the next line (D195)."""
        names = ("Barbell bench press, paused on the chest", *NAMES[1:])
        plan = {
            "sessions": [
                {"name": "Day 1: legs", "exercises": [{"name": n, "prescription": "3 × 8 reps"} for n in names]}
            ]
        }
        first = ["DAY 1 Legs about 30 min", "Barbell bench press, paused on 3 × 8 reps", "the chest"]
        first += [f"{name} 3 × 8 reps" for name in names[1:]]
        self.assertEqual(self.tool.bad_breaks(self.tool.Stream(rows(first)), plan), [])

    def test_a_band_that_wraps_around_its_minutes(self):
        """A long title's first line ends where the minutes start; its rest comes on the next line (D195)."""
        name = "Day 1: legs, press and carry, moderate row"
        plan = {"sessions": [{"name": name, "minutes": "about 41 of your 60 min, warm-up included"}]}
        plan["sessions"][0]["exercises"] = [{"name": n, "prescription": "3 × 10 reps"} for n in NAMES]
        first = ["DAY 1 Legs, press and carry, about 41 min", "moderate row", *self.exercises(*NAMES)]
        self.assertEqual(self.tool.bad_breaks(self.tool.Stream(rows(first)), plan), [])

    def test_lines_by_place(self):
        """A right-aligned dose reads on its name's line, whatever order pdftotext gives the words in."""
        words = [(250, 10, 22, "reps"), (40, 10, 22, "Squat"), (200, 10, 22, "3"), (40, 24, 34, "rest")]
        got = [row["words"] for row in self.tool.page_rows(1, words)]
        self.assertEqual(got, [["Squat", "3", "reps"], ["rest"]])

    def test_a_label_ending_a_page(self):
        self.assertEqual(
            self.breaks(["DAY 1 Legs about 30 min"], self.exercises(*NAMES)), ["a label ends a page: Day 1: legs"]
        )


FILLER = "Keep a steady pace and eat protein with every meal so the week holds together for you".split()


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium or Chrome and pdftotext")
class LineTest(unittest.TestCase):
    """Every length a paragraph can take, so one of them lands on the line's end, where the fault shows."""

    def test_a_range_keeps_both_ends_at_every_length(self):
        home = sample_home()
        keep(home, habits=[" ".join(FILLER[:n]) + " about 2,750–3,350 kcal a day." for n in range(1, len(FILLER))])
        self.assertEqual(line_check(home)["range_splits"], "0")

    def test_no_paragraph_ends_on_one_short_word_at_any_length(self):
        home = sample_home()
        keep(home, habits=[" ".join(FILLER[:n]) + " and it." for n in range(4, len(FILLER))])
        self.assertEqual(line_check(home)["lone_words"], "0")


EMPTY_FONTCONFIG = "<?xml version='1.0'?>\n<fontconfig></fontconfig>\n"
HOSTILE_FONTCONFIG = """<?xml version='1.0'?>
<fontconfig>
  <match target="font"><edit name="hintstyle" mode="assign"><const>hintfull</const></edit></match>
  <match target="pattern"><edit name="family" mode="prepend"><string>Liberation Mono</string></edit></match>
</fontconfig>
"""


def pixels(pdf):
    """Every page's pixels at phone size, as one hash per page."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    subprocess.run(["pdftoppm", "-r", "130", "-png", pdf, os.path.join(folder, "p")], check=True)
    out = []
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), "rb") as f:
            out.append(hashlib.sha256(f.read()).hexdigest())
    return out


def isolated():
    """No system font at all, another locale and another timezone: a machine with nothing in common. C is
    the one locale besides en_US every Linux has; LANGUAGE asks for German anyway."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    conf = os.path.join(folder, "fonts.conf")
    with open(conf, "w", encoding="utf-8") as f:
        f.write(EMPTY_FONTCONFIG)
    # LC_MEASUREMENT stays: units are the person's choice, and they change what the page says
    env = {"FONTCONFIG_FILE": conf, "FONTCONFIG_PATH": folder, "LANG": "C", "LC_MEASUREMENT": "en_US.UTF-8"}
    return {**env, "LANGUAGE": "de", "TZ": "Asia/Tokyo", "XDG_CACHE_HOME": folder}


@unittest.skipUnless(BROWSER and shutil.which("pdftoppm") and shutil.which("pdffonts"), "needs Chromium and poppler")
class SelfContainedTest(unittest.TestCase):
    """D185: the print never reads the machine's fonts. The engine always gives the browser an empty fontconfig,
    so two of its prints match by construction: what these prove is that nothing gets round it, a hostile
    setup, a locale or a browser told the same thing directly."""

    def printed(self, verb, home, **more):
        out, code = helpers.run(home, verb, env=test_export.env(VITRUVIAN_BROWSERS=BROWSER, **more))
        self.assertEqual(code, 0, out)
        return out["pdf"]

    def check(self, verb):
        home = sample_home()
        normal = self.printed(verb, home)
        alone = self.printed(verb, home, **isolated())
        self.assertNotEqual(normal, alone)
        self.assertEqual(pixels(normal), pixels(alone))

    def test_the_plan_is_pixel_identical_with_no_system_font_and_another_locale(self):
        self.check("plan-pdf")

    def test_the_record_is_too(self):
        self.check("export-pdf")

    def test_a_hostile_font_setup_changes_nothing(self):
        """A user's own fontconfig forcing full hinting and another sans-serif: the print never reads it."""
        config = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        os.makedirs(os.path.join(config, "fontconfig"))
        with open(os.path.join(config, "fontconfig", "fonts.conf"), "w", encoding="utf-8") as f:
            f.write(HOSTILE_FONTCONFIG)
        home = sample_home()
        self.assertEqual(
            pixels(self.printed("plan-pdf", home)), pixels(self.printed("plan-pdf", home, XDG_CONFIG_HOME=config))
        )

    def test_the_print_matches_a_browser_told_directly_to_see_no_fonts(self):
        """Nothing of the engine between: the literal proof, FONTCONFIG_FILE at an empty config. The browser
        measures the page and prints the page made as tall as it measured, as the engine does (D188, D199)."""
        home = sample_home()
        normal = self.printed("plan-pdf", home)
        page, _ = measured_page(home)
        self.assertEqual(pixels(normal), pixels(print_directly(page)))

    def test_a_character_the_faces_lack_prints_from_a_system_font(self):
        home = sample_home()
        keep(home, food="Protein with every meal, and a Гиря swing.")
        rows = subprocess.run(["pdffonts", self.printed("plan-pdf", home)], capture_output=True, text=True).stdout
        self.assertGreater(len(rows.splitlines()) - 2, 2, rows)

    def test_only_the_bundled_face_and_it_is_embedded(self):
        for verb in ("plan-pdf", "export-pdf"):
            rows = subprocess.run(["pdffonts", self.printed(verb, sample_home())], capture_output=True, text=True)
            lines = rows.stdout.splitlines()[2:]
            self.assertEqual(len(lines), 2, rows.stdout)
            for line in lines:
                self.assertRegex(line, r"^[A-Z]{6}\+AdwaitaSans\s+CID TrueType\s+Identity-H\s+yes yes yes")


def card_days(home):
    name = sorted(os.listdir(os.path.join(home, "plans")))[-1]
    with open(os.path.join(home, "plans", name), encoding="utf-8") as f:
        return json.load(f)["sessions"]


if __name__ == "__main__":
    unittest.main()
