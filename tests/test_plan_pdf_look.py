"""D195: the plan PDF as a business would hand it to you, read back from the real print. Not a mutant suite:
mutants never start a browser (tests/test_plan_pdf.py holds the page's markup). What D199's one page needs
from the print stays in tests/test_plan_pdf_print.py."""

import html
import re
import shutil
import subprocess
import unittest

import helpers
import pdf_read
import test_plan_pdf
from test_export_pdf import BROWSER, squash
from test_plan_notes import add
from test_plan_pdf import card_plan, keep, sample_home, with_a_note, with_a_stop
from test_plan_pdf_print import CLOSING, WALK, card_days, page_sizes, real_print
from vitruvian import pdf_type, plan_export

# its hand-made plans show as saved, never held to the check again (test_plan_pdf)
setUpModule, tearDownModule = test_plan_pdf.setUpModule, test_plan_pdf.tearDownModule

WIDTH = plan_export.WIDTH_PT
LEFT, RIGHT = plan_export.SIDE_PT, plan_export.WIDTH_PT - plan_export.SIDE_PT
# an exercise's number stands in its own column; the name, its dose's other parts and the note start past it
NUMBER_COLUMN = 24 * pdf_type.PX
# a day's band: its text starts past the accent's edge, and its minutes end short of the column's right edge
BAND_TEXT, BAND_PAD = 14 * pdf_type.PX, 12 * pdf_type.PX
# Vitruvian's own block: its lines 12 px in, past its 3 px accent edge (round 40, H2)
OWN_EDGE, OWN_TEXT = 3 * pdf_type.PX, 12 * pdf_type.PX
AGENT = plan_export.AGENT_TITLE.upper()
# the focus starts past its label's column, and a progression line past its kind's
FOCUS_TEXT = (45 + 11) * pdf_type.PX
KIND_TEXT = (77 + 11) * pdf_type.PX


def printed_lines(home):
    out, _, pages = real_print(home)
    return out["pdf"], len(pages), pdf_read.lines(out["pdf"])


def rgb(color):
    return tuple(int(color[n : n + 2], 16) for n in (1, 3, 5))


def ink_of(pdf, word):
    """The darkest pixel of a word, as (r, g, b): the color its glyphs are drawn in."""
    page = pdf_read.Raster(pdf, word.page)
    return min((c for _, _, c in page.inked(word.x0, word.y0, word.x1, word.y1)), key=sum)


def near(color, want, delta=14):
    return max(abs(a - b) for a, b in zip(color, rgb(want), strict=True)) <= delta


def parts(ex):
    """An exercise's dose, split as the page sets it: the work on the right, the rest under the name."""
    work, *rest = ex["prescription"].split(" · ")
    return work, rest


def name_line(found, k, ex):
    """The index of the line that starts exercise k of its day: its number, its name, its dose on the right;
    None when no line does."""
    work, _ = parts(ex)
    for n, line in enumerate(found):
        if line.words[0].text != str(k):
            continue
        rest = squash(" ".join(w.text for w in line.words[1:]))
        if rest.endswith(squash(work)) and squash(ex["name"]).startswith(rest[: -len(squash(work))]):
            return n
    return None


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class RowTest(unittest.TestCase):
    """D195 item 3: each exercise is a numbered row. Its number in the day, in the accent; its name on the left
    and its dose right-aligned on the name's line; rest and reserve under the name; the agent's note under them
    in the soft gray (round 20); a thin rule closing the row."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)
        cls.days = card_plan(cls.home)["sessions"]
        cls.found = [
            (k, ex, name_line(cls.lines, k, ex)) for day in cls.days for k, ex in enumerate(day["exercises"], 1)
        ]

    @property
    def rows(self):
        """Each exercise as (its number, it, its first line), or the test fails on the first without its row."""
        for k, ex, n in self.found:
            self.assertIsNotNone(n, f"no numbered row for {k} {ex['name']}")
        return self.found

    def test_every_exercise_is_numbered_from_one_in_its_day(self):
        self.assertEqual(len(self.rows), sum(len(day["exercises"]) for day in self.days))
        self.assertEqual(len({n for _, _, n in self.rows}), len(self.rows))

    def test_the_number_stands_at_the_left_edge_in_the_accent(self):
        for k, ex, n in self.rows:
            number = self.lines[n].words[0]
            self.assertAlmostEqual(number.x0, LEFT, delta=1.5, msg=ex["name"])
            self.assertTrue(near(ink_of(self.pdf, number), pdf_type.ACCENT), (k, ex["name"]))

    def test_the_name_starts_past_the_number_column(self):
        for _, ex, n in self.rows:
            self.assertAlmostEqual(self.lines[n].words[1].x0, LEFT + NUMBER_COLUMN, delta=0.5, msg=ex["name"])

    def test_the_dose_is_right_aligned_on_the_names_line(self):
        for _, ex, n in self.rows:
            line = self.lines[n]
            self.assertAlmostEqual(line.words[-1].x1, RIGHT, delta=0.5, msg=ex["name"])
            name_end = max(w.x1 for w in line.words if w.x0 < RIGHT - 100)
            self.assertGreater(line.words[-1].x1 - name_end, 20, ex["name"])

    def test_rest_and_reserve_under_the_name(self):
        """What follows the work, in the plan's order, on the line under the name and starting where it does."""
        for _, ex, n in self.rows:
            _, rest = parts(ex)
            if not rest:
                continue
            under = self.lines[n + 1]
            self.assertEqual(squash(under.text), squash(" · ".join(rest)), ex["name"])
            self.assertAlmostEqual(under.x0, LEFT + NUMBER_COLUMN, delta=0.5, msg=ex["name"])

    def test_the_agents_note_under_them_in_the_soft_gray(self):
        """Round 20: one step darker than the muted gray it had, the rest line's soft one, and smaller than it."""
        noted = [(ex, n) for _, ex, n in self.rows if ex["workaround"]]
        self.assertTrue(noted)
        for ex, n in noted:
            note = self.lines[n + (2 if parts(ex)[1] else 1)]
            self.assertEqual(squash(note.text), squash(ex["workaround"]), ex["name"])
            self.assertAlmostEqual(note.x0, LEFT + NUMBER_COLUMN, delta=0.5, msg=ex["name"])
            self.assertTrue(near(ink_of(self.pdf, note.words[0]), pdf_type.SOFT), ex["name"])

    def test_no_equipment_line(self):
        """D188: the equipment stays on the tab, with its link."""
        texts = {squash(line.text) for line in self.lines}
        geared = [ex for _, ex, _ in self.rows if ex["gear"]]
        self.assertTrue(geared)
        for ex in geared:
            self.assertNotIn(squash(ex["gear"]), texts, ex["name"])

    def test_no_note_no_note_line(self):
        """A row without the agent's note ends with its rest line: the next line is the next row's, a day's band
        or a label."""
        quiet = [(ex, n) for _, ex, n in self.rows if not ex["workaround"] and not ex["bad_weather"]]
        self.assertTrue(quiet)
        starts = {n for _, _, n in self.rows}
        for ex, n in quiet:
            after = n + (2 if parts(ex)[1] else 1)
            if after < len(self.lines):
                line = self.lines[after]
                band = line.text.startswith("DAY ")
                self.assertTrue(after in starts or band or line.text.isupper(), (ex["name"], line))

    def test_the_parts_of_a_row_each_take_one_size(self):
        """Every name and dose one size, every rest line another, every note a third, the note the smallest."""

        def size(word):
            return round(word.y1 - word.y0, 1)

        names = {size(self.lines[n].words[1]) for _, _, n in self.rows}
        doses = {size(self.lines[n].words[-1]) for _, _, n in self.rows}
        subs = {size(self.lines[n + 1].words[0]) for _, ex, n in self.rows if parts(ex)[1]}
        notes = {size(self.lines[n + 2].words[0]) for _, ex, n in self.rows if ex["workaround"] and parts(ex)[1]}
        self.assertEqual((len(names), len(subs), len(notes)), (1, 1, 1), (names, subs, notes))
        self.assertEqual(names, doses)
        self.assertGreater(min(names), min(subs))
        self.assertGreater(min(subs), min(notes))

    def test_a_thin_rule_closes_each_row(self):
        """One rule between two rows of a day on a page: thin, in the faint gray, the column's width."""
        rules = pdf_read.rules(self.pdf, self.pages, LEFT + 1, RIGHT - 1)
        faint = [r for r in rules if near(r.color, pdf_type.FAINT, 10)]
        for (_, _, a), (k, ex, b) in zip(self.rows, self.rows[1:], strict=False):
            if k == 1 or self.lines[a].page != self.lines[b].page:
                continue
            between = [r for r in faint if r.page == self.lines[a].page and self.lines[a].y1 < r.top < self.lines[b].y0]
            self.assertEqual(len(between), 1, (ex["name"], between))
            self.assertAlmostEqual(between[0].thickness, 0.5, delta=0.15, msg=ex["name"])


TEXT_RUN = re.compile(r'<text top="([\d.]+)" left="([\d.]+)"[^>]* font="(\d+)">(.*?)</text>')
FONTSPEC = re.compile(r'<fontspec id="(\d+)" size="[\d.]+" family="([^"]+)"')


def weighted_runs(pdf):
    """Each run of text on the pages with the face it is set in, as (page, text, semibold): pdftohtml names the two
    bundled faces by their subsets, and the heading "Training plan" says which one is the semibold."""
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", pdf], capture_output=True, text=True).stdout
    families = dict(FONTSPEC.findall(xml))
    runs = []
    for n, body in enumerate(re.findall(r"<page [^>]*>(.*?)</page>", xml, re.S), 1):
        for _, _, font, text in TEXT_RUN.findall(body):
            runs.append((n, html.unescape(re.sub(r"<[^>]+>", "", text)), families[font]))
    bold = next(family for _, text, family in runs if "Training plan" in text)
    return [(n, text, family == bold) for n, text, family in runs]


def band_of(name):
    """What a day's band reads, from the day's name as the agent wrote it: "Day 1: upper body" opens as "DAY 1"
    and "Upper body"."""
    found = re.fullmatch(r"(Day \d+): (.*)", name)
    return found.group(1), found.group(2)[:1].upper() + found.group(2)[1:]


def band_line(found, label, title):
    """The index of the line that opens a day: its label in capitals, its title, then the minutes; None when no
    line does."""
    want = squash(f"{label.upper()} {title}")
    for n, line in enumerate(found):
        if squash(line.text).startswith(want):
            return n
    return None


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class BandTest(unittest.TestCase):
    """D195 item 2: each day opens with a band: the accent's light tint, a 2.5 pt accent edge on the left, "DAY 1"
    in small accent capitals, the day's name as the band's title, and the tab's minutes on the right."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)
        cls.days = card_plan(cls.home)["sessions"]
        cls.found = [band_line(cls.lines, *band_of(day["name"])) for day in cls.days]

    @property
    def bands(self):
        for day, n in zip(self.days, self.found, strict=True):
            self.assertIsNotNone(n, f"no band for {day['name']}")
        return list(zip(self.days, self.found, strict=True))

    def test_the_label_and_the_title_from_the_days_name(self):
        """ "Day 1: upper body" opens as "DAY 1" and "Upper body"."""
        for day, n in self.bands:
            label, _ = band_of(day["name"])
            words = self.lines[n].words
            self.assertEqual(" ".join(w.text for w in words[:2]), label.upper(), day["name"])
            self.assertTrue(near(ink_of(self.pdf, words[0]), pdf_type.ACCENT), day["name"])
            self.assertTrue(near(ink_of(self.pdf, words[2]), pdf_type.INK), day["name"])
            self.assertGreater(words[2].y1 - words[2].y0, 1.5 * (words[0].y1 - words[0].y0), day["name"])

    def test_the_minutes_on_the_right(self):
        for day, n in self.bands:
            figure = day["minutes"].split(" of ")[0].split(" min")[0]
            line = self.lines[n]
            self.assertTrue(squash(line.text).endswith(squash(f"{figure} min")), (day["name"], line))
            self.assertAlmostEqual(line.words[-1].x1, RIGHT - BAND_PAD, delta=0.5, msg=day["name"])
            self.assertTrue(near(ink_of(self.pdf, line.words[-1]), pdf_type.SOFT), day["name"])

    def test_the_tint_and_the_accent_edge(self):
        for _, n in self.bands:
            line = self.lines[n]
            page = pdf_read.Raster(self.pdf, line.page)
            y = int(line.words[0].y1 * page.scale) - 2

            def at(x, page=page, y=y):
                return page.rgb(int(x * page.scale), y)

            self.assertTrue(near(at(LEFT + 1.25), pdf_type.ACCENT, 6), (n, at(LEFT + 1.25)))
            self.assertTrue(near(at(LEFT + 4), pdf_type.TINT, 3), (n, at(LEFT + 4)))
            self.assertTrue(near(at(RIGHT - 3), pdf_type.TINT, 3), (n, at(RIGHT - 3)))
            self.assertEqual(at(RIGHT + 1.5), (255, 255, 255))
            self.assertEqual(at(LEFT - 1.5), (255, 255, 255))
            edge = [
                x for x in range(int((LEFT - 1) * 8), int((LEFT + 6) * 8)) if near(page.rgb(x, y), pdf_type.ACCENT, 30)
            ]
            self.assertAlmostEqual(len(edge) / page.scale, 2.5, delta=0.25, msg=n)

    def test_the_label_starts_inside_the_band(self):
        for day, n in self.bands:
            self.assertAlmostEqual(self.lines[n].x0, LEFT + BAND_TEXT, delta=0.5, msg=day["name"])


# the faces' ascent and descent, in ems: a word's box from pdftotext is the two together
ASCENT, DESCENT = 0.96875, 0.2421875


def baseline(word):
    size = (word.y1 - word.y0) / (ASCENT + DESCENT)
    return word.y1 - DESCENT * size


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class HeaderTest(unittest.TestCase):
    """D195 item 1: a small brand line, the md-human mark and "VITRUVIAN" in small capitals in the accent; then
    "Training plan" as the title with the date right-aligned on its baseline; then a heavy rule, and "FOCUS" as a
    small label beside the focus."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)
        cls.page = pdf_read.Raster(cls.pdf)
        cls.first = [line for line in cls.lines if line.page == 1]

    def brand(self):
        line = self.first[0]
        self.assertEqual(line.text, "VITRUVIAN")
        return line.words[0]

    def test_the_brand_line_comes_first_in_the_accent(self):
        word = self.brand()
        self.assertTrue(near(ink_of(self.pdf, word), pdf_type.ACCENT), ink_of(self.pdf, word))
        self.assertLess(word.y1 - word.y0, 13)

    def test_the_mark_stands_before_it_on_the_left_edge(self):
        word = self.brand()
        mark = self.page.ink_box(LEFT - 2, word.y0 - 4, word.x0 - 0.5, word.y1 + 4, dark=pdf_read.WHITE)
        self.assertIsNotNone(mark, "nothing before the brand")
        self.assertAlmostEqual(mark.x0, LEFT, delta=0.5)
        self.assertGreaterEqual(word.x0 - mark.x1, 4)
        self.assertAlmostEqual(mark.height, plan_export.MARK_PX * pdf_type.PX, delta=0.5)
        inked = [c for _, _, c in self.page.inked(LEFT - 2, word.y0 - 4, word.x0 - 0.5, word.y1 + 4)]
        self.assertTrue(near(min(inked, key=sum), pdf_type.ACCENT, 12), min(inked, key=sum))
        # its edges blend the accent with the white: never a gray
        self.assertTrue(all(r >= g >= b for r, g, b in inked))
        caps = self.page.ink_box(word.x0, word.y0, word.x0 + 5, word.y1, dark=pdf_read.WHITE)
        self.assertAlmostEqual(mark.middle, caps.middle, delta=0.6)

    def title_line(self):
        line = self.first[1]
        self.assertEqual(" ".join(w.text for w in line.words[:2]), "Training plan")
        return line

    def test_the_title_then_the_date_on_its_baseline_on_the_right(self):
        line = self.title_line()
        self.assertEqual(" ".join(w.text for w in line.words[2:]), "Oct 30, 2026")
        self.assertAlmostEqual(line.words[0].x0, LEFT, delta=0.6)
        self.assertAlmostEqual(line.words[-1].x1, RIGHT, delta=0.5)
        self.assertAlmostEqual(baseline(line.words[0]), baseline(line.words[-1]), delta=0.3)
        self.assertTrue(near(ink_of(self.pdf, line.words[-1]), pdf_type.MUTED), ink_of(self.pdf, line.words[-1]))

    def test_the_title_is_the_pages_largest_type(self):
        line = self.title_line()
        size = line.words[0].y1 - line.words[0].y0
        others = [w.y1 - w.y0 for other in self.lines if other is not line for w in other.words]
        self.assertGreater(size, 1.4 * max(others))

    def test_the_date_shows_once(self):
        self.assertEqual(sum("2026" in line.text for line in self.lines), 1)

    def test_a_heavy_rule_under_the_title(self):
        line = self.title_line()
        focus = self.first[2]
        rules = [r for r in pdf_read.rules(self.pdf, 1, LEFT + 1, RIGHT - 1) if line.y1 < r.top < focus.y0]
        self.assertEqual(len(rules), 1, rules)
        self.assertTrue(near(rules[0].color, pdf_type.INK, 12), rules[0])
        self.assertAlmostEqual(rules[0].thickness, 1.25, delta=0.15)

    def test_focus_a_small_label_beside_the_focus(self):
        line = self.first[2]
        label, focus = line.words[0], line.words[1]
        self.assertEqual(label.text, "FOCUS")
        self.assertEqual(" ".join(w.text for w in line.words[1:]), " · ".join(card_plan(self.home)["focus"]))
        self.assertAlmostEqual(label.x0, LEFT, delta=0.5)
        self.assertAlmostEqual(focus.x0, LEFT + FOCUS_TEXT, delta=0.5)
        self.assertAlmostEqual(baseline(label), baseline(focus), delta=0.3)
        self.assertLess(label.y1 - label.y0, focus.y1 - focus.y0)
        self.assertTrue(near(ink_of(self.pdf, label), pdf_type.MUTED), ink_of(self.pdf, label))


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class ClosingTest(unittest.TestCase):
    """D195 item 4: the closing block opens with a heavy rule. Progression, Habits and Food are stacked sections,
    each under a small accent label, with thin rules between them; progression's kinds sit in a bold left
    column with their lines beside them."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        keep(cls.home, habits=[WALK, "Protein at every meal"])
        egfr = helpers.entry("egfr", 55.0, "2026-10-30", "document", unit="mL/min/1.73m2")
        add(cls.home, helpers.after_plan(cls.home, [egfr]))
        cls.plan = card_plan(cls.home)
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)
        cls.at = {line.text: n for n, line in enumerate(cls.lines) if line.text in CLOSING}

    def labels(self):
        self.assertEqual(sorted(self.at), sorted(CLOSING))
        return [self.at[label] for label in CLOSING]

    def rules_between(self, a, b):
        top, bottom = self.lines[a], self.lines[b]
        self.assertEqual(top.page, bottom.page)
        found = pdf_read.rules(self.pdf, self.pages, LEFT + 1, RIGHT - 1)
        return [r for r in found if r.page == top.page and top.y1 < r.top < bottom.y0]

    def test_a_heavy_rule_opens_the_block(self):
        """Under the last row's own thin rule."""
        first = self.labels()[0]
        rules = self.rules_between(first - 1, first)
        heavy = [r for r in rules if near(r.color, pdf_type.INK, 12)]
        self.assertEqual(len(heavy), 1, rules)
        self.assertAlmostEqual(heavy[0].thickness, 1.25, delta=0.15)
        self.assertFalse([r for r in rules if r not in heavy and not near(r.color, pdf_type.FAINT, 10)], rules)

    def test_each_section_under_a_small_accent_label(self):
        for n in self.labels():
            word = self.lines[n].words[0]
            self.assertAlmostEqual(word.x0, LEFT, delta=0.5)
            self.assertTrue(near(ink_of(self.pdf, word), pdf_type.ACCENT), (word, ink_of(self.pdf, word)))
            self.assertLess(word.y1 - word.y0, self.lines[n + 1].words[-1].y1 - self.lines[n + 1].words[-1].y0)

    def test_thin_rules_between_the_sections(self):
        for n in self.labels()[1:]:
            rules = self.rules_between(n - 1, n)
            self.assertEqual(len(rules), 1, (self.lines[n].text, rules))
            self.assertTrue(near(rules[0].color, pdf_type.FAINT, 10), rules[0])
            self.assertAlmostEqual(rules[0].thickness, 0.5, delta=0.15)

    def test_each_kind_in_its_column_its_line_beside_it(self):
        """ "Lifts" on the left, its line beside it and every wrapped line under the line, not the kind."""
        start, end = self.labels()[0] + 1, self.labels()[1]
        rows = self.lines[start:end]
        kinds = [label[:-1] for label in (line.split(" ", 1)[0] for line in self.plan["progression"])]
        led = [line for line in rows if line.words[0].text in kinds]
        self.assertEqual([line.words[0].text for line in led], kinds)
        for line in rows:
            text = line.words[1] if line in led else line.words[0]
            self.assertAlmostEqual(text.x0, LEFT + KIND_TEXT, delta=0.5, msg=line)
            if line in led:
                self.assertAlmostEqual(line.words[0].x0, LEFT, delta=0.5, msg=line)
        said = squash(" ".join(line.text for line in rows))
        for line in self.plan["progression"]:
            kind, text = line.split(": ", 1)
            self.assertIn(squash(f"{kind} {text}".split(" ", 1)[1]), said)
            self.assertNotIn(squash(f"{kind}:"), said)

    def test_habits_as_paragraphs_with_no_bullet(self):
        start, end = self.labels()[1] + 1, self.labels()[2]
        rows = self.lines[start:end]
        self.assertFalse([line for line in rows if "•" in line.text])
        for line in rows:
            self.assertAlmostEqual(line.x0, LEFT, delta=0.5, msg=line)
        self.assertEqual(squash(" ".join(line.text for line in rows)), squash(" ".join(self.plan["habits"])))

    def test_the_kidney_line_is_vitruvians_in_the_attention_color(self):
        """The record's line, never the agent's: in Vitruvian's own block over the plan, no longer under Food (round
        40, H2), and in the doctor lines' color, as it ends with one (round 18)."""
        agent = next(n for n, line in enumerate(self.lines) if line.text == AGENT)
        rows = [n for n, line in enumerate(self.lines) if "eGFR" in line.text]
        self.assertTrue(rows)
        self.assertLess(rows[0], agent)
        self.assertTrue(near(ink_of(self.pdf, self.lines[rows[0]].words[0]), pdf_type.ACCENT), self.lines[rows[0]])
        food = self.lines[self.labels()[2] + 1]
        self.assertTrue(near(ink_of(self.pdf, food.words[0]), pdf_type.INK), food)
        self.assertNotIn("eGFR", " ".join(line.text for line in self.lines[self.labels()[2] :]))


def lines_saying(found, text):
    """The run of lines that print `text`, from the line it starts on; [] when none does."""
    want = squash(text)
    for n, line in enumerate(found):
        if not want.startswith(squash(line.text)):
            continue
        run, said = [line], squash(line.text)
        for after in found[n + 1 :]:
            if said == want or not want.startswith(said + squash(after.text)):
                break
            run.append(after)
            said += squash(after.text)
        if said == want:
            return run
    return []


@unittest.skipUnless(BROWSER and shutil.which("pdftotext") and shutil.which("pdftoppm"), "needs Chromium and poppler")
class DoctorBlockTest(unittest.TestCase):
    """D195 item 7: the doctor lines keep their own block in the attention color; since round 40 (H2) that block is
    all of Vitruvian's lines, under the heading and before the agent's words, on the accent's edge with no tint, so it
    never reads as a day's band."""

    @classmethod
    def setUpClass(cls):
        cls.home = with_a_note(sample_home())
        cls.plan = card_plan(cls.home)
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)
        cls.block = [line for note in cls.plan["health_notes"] for line in lines_saying(cls.lines, note)]

    def test_the_lines_word_for_word_before_the_agents_words(self):
        self.assertTrue(self.plan["health_notes"])
        self.assertEqual(
            squash(" ".join(line.text for line in self.block)), squash(" ".join(self.plan["health_notes"]))
        )
        heading = next(n for n, line in enumerate(self.lines) if line.text == plan_export.OWN_TITLE.upper())
        agent = next(n for n, line in enumerate(self.lines) if line.text == AGENT)
        self.assertLess(heading, self.lines.index(self.block[0]))
        self.assertLess(self.lines.index(self.block[-1]), agent)

    def test_in_the_attention_color_on_the_accent_edge_with_no_tint(self):
        for line in self.block:
            self.assertTrue(near(ink_of(self.pdf, line.words[0]), pdf_type.ACCENT), line)
            self.assertAlmostEqual(line.x0, LEFT + OWN_TEXT, delta=0.5, msg=line)
            page = pdf_read.Raster(self.pdf, line.page)
            y = int(line.words[0].y1 * page.scale) - 1
            self.assertFalse(near(page.rgb(int((RIGHT - 3) * page.scale), y), pdf_type.TINT, 3), line)
            edge = [
                x for x in range(int((LEFT - 1) * 8), int((LEFT + 6) * 8)) if near(page.rgb(x, y), pdf_type.ACCENT, 30)
            ]
            self.assertAlmostEqual(len(edge) / page.scale, OWN_EDGE, delta=0.25, msg=line)

    def test_no_accent_divider_left(self):
        """D188's hairline divider is gone: the accent draws only the bands' and this block's edges (D195)."""
        found = pdf_read.rules(self.pdf, self.pages, LEFT + 1, RIGHT - 1)
        self.assertFalse([r for r in found if near(r.color, pdf_type.ACCENT, 40)], found)

    def test_a_stop_prints_in_the_block(self):
        home = with_a_stop(sample_home())
        stop = card_plan(home)["stop"]
        self.assertTrue(stop)
        pdf, _, found = printed_lines(home)
        lines = lines_saying(found, stop)
        self.assertTrue(lines, stop)
        self.assertTrue(near(ink_of(pdf, lines[0].words[0]), pdf_type.ACCENT), lines[0])


# the mock's margins, in points: no footer, so the bottom margin is the page's own (D195)
MOCK_TOP, MOCK_SIDE, MOCK_BOTTOM = 24, 22.5, 25.5


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium and pdftotext")
class NoFooterTest(unittest.TestCase):
    """D195 item 5: no footer and no page numbers, anywhere. "Checked by Vitruvian" is said once, in Vitruvian's own
    block over the plan (round 40, H2: D182 and D195 closed the plan with it, right after the agent's words)."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.pdf, cls.pages, cls.lines = printed_lines(cls.home)

    def test_one_page(self):
        self.assertEqual(self.pages, 1)

    def test_no_page_number(self):
        for line in self.lines:
            self.assertNotRegex(line.text, r"\b\d+ of \d+\b|^Page \d", line)

    def test_nothing_in_the_bottom_margin(self):
        [height] = page_sizes(self.pdf)
        for line in self.lines:
            self.assertLessEqual(line.y1, height - MOCK_BOTTOM + 0.5, line)

    def test_the_check_once_in_vitruvians_block(self):
        """The tab's own line, never a bare "Checked by Vitruvian" (round 38, G-9), with what it didn't check and the
        read-it-yourself line under it, as the tab says them (round 32; D375), all before the agent's words."""
        checked = [line for line in self.lines if "Checked by Vitruvian" in line.text]
        self.assertEqual(len(checked), 1)
        tab = card_plan(self.home)
        agent = next(n for n, line in enumerate(self.lines) if line.text == AGENT)
        said = " ".join(line.text for line in self.lines[self.lines.index(checked[0]) : agent])
        self.assertEqual(squash(said), squash(" ".join((tab["checked"], tab["not_checked"], tab["read_yourself"]))))
        self.assertEqual(checked[0].page, 1)
        self.assertAlmostEqual(checked[0].x0, MOCK_SIDE + OWN_TEXT, delta=0.5)

    def test_no_check_no_line(self):
        """Under a stop the tab claims nothing (D177), and neither does the page."""
        _, _, lines = printed_lines(with_a_stop(sample_home()))
        self.assertFalse([line for line in lines if "Checked" in line.text or re.search(r"\d of \d", line.text)])

    def test_the_column_runs_margin_to_margin(self):
        """The mock's margins: every line starts at the left one or inside it, none passes the right one, and
        the first starts at the top one."""
        self.assertAlmostEqual(min(line.x0 for line in self.lines), MOCK_SIDE, delta=0.5)
        self.assertLessEqual(max(w.x1 for line in self.lines for w in line.words), WIDTH - MOCK_SIDE + 0.5)
        first = self.lines[0]
        # a glyph box a hair taller than its line box
        self.assertGreaterEqual(first.y0, MOCK_TOP - 1, first)
        self.assertLess(first.y0, MOCK_TOP + 2, first)


HYPHENATED_FILLER = "Keep a steady pace and eat protein with every meal so the week holds together for you".split()


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium and pdftotext")
class HyphenTest(unittest.TestCase):
    """D195 item 8: a word never breaks at its own hyphen, "pull-" / "aparts". Every length a habit can take, so
    one of them meets the line's end at the hyphen."""

    def test_a_word_made_of_words_stays_whole(self):
        home = sample_home()
        tail = " then band pull-aparts and a 5-minute walk."
        filler = HYPHENATED_FILLER
        keep(home, habits=[" ".join(filler[:n]) + tail for n in range(1, len(filler))])
        _, _, lines = printed_lines(home)
        self.assertGreater(sum("pull-aparts" in line.text for line in lines), 10)
        self.assertEqual([line.text for line in lines if line.words[-1].text.endswith("-")], [])

    def test_the_text_keeps_its_hyphen(self):
        """A search for "pull-aparts" in the PDF finds it: the page holds the word with a span, not a joiner."""
        home = sample_home()
        keep(home, habits=["Spend the warm-up on band pull-aparts."])
        _, _, lines = printed_lines(home)
        self.assertTrue(any("pull-aparts." in line.text for line in lines))


@unittest.skipUnless(BROWSER and shutil.which("pdftohtml") and shutil.which("pdftotext"), "needs Chromium and poppler")
class CritiqueTest(unittest.TestCase):
    """The fresh read's findings that keep the decided rules (19-critique.md): a band's title on one edge for every
    day, and a dose's figures bold with its units in the regular weight."""

    def test_every_bands_title_starts_on_one_edge(self):
        """ "DAY 1" and "DAY 10" are of two widths: the title after them starts at one place."""
        home = sample_home()
        exercises = card_days(home)[2]["exercises"]
        keep(home, sessions=[{"name": f"Day {n}: rowing", "exercises": exercises} for n in range(1, 12)])
        _, _, found = printed_lines(home)
        bands = [line for line in found if line.text.startswith("DAY ") and "Rowing" in line.text]
        self.assertGreater(len(bands), 10)
        titles = [line.words[2].x0 for line in bands]
        self.assertLess(max(titles) - min(titles), 0.3, titles)

    def test_a_doses_figures_bold_and_its_units_regular(self):
        """ "4 × 6–8" in the semibold, "reps" in the regular; "10" and "min" likewise."""
        pdf, _, _ = printed_lines(sample_home())
        runs = weighted_runs(pdf)
        for figure in ("4 × 6–8", "10", "3 × 30"):
            self.assertIn((figure, True), [(text.strip(), bold) for _, text, bold in runs], figure)
        units = [bold for _, text, bold in runs if text.strip() in ("reps", "min", "s")]
        self.assertTrue(units)
        self.assertFalse(any(units), units)


if __name__ == "__main__":
    unittest.main()
