"""R51-8 (D459): side by side with Fitness, the record PDF printed "45" over "mL/kg/min" and "126/79" over "mmHg".
A number keeps its unit, a comparator its number, a month its day and hours their minutes, on every line the record
PDF prints. The halves keep the owner's shares wherever each column's widest piece fits, and a column that needs more
takes it from the others; when a half can't hold every piece whole, Daily and Fitness each take the full width. Every
value is synthetic: the widths are every one the engine can print, read from its own formatters across each metric's
bounds."""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

import helpers
import test_record_pdf
from test_daily_ideals import days
from test_export_pdf import BROWSER, real_print
from vitruvian import daily, dictionary, export, face_widths, ideal, night_zone, pdf_type, units, views_add

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import print_widths  # noqa: E402

HALF = (export.WIDTH_PT - export.PAIR_GAP_PT) / 2
SYSTEMS = ("us", "metric")
DAILY_HEAD = ["30-day average", "Date", "Ideal"]
FITNESS_HEAD = ["Latest", "Date", "Ideal"]
# a space a line may break at, where it must not: between a number and its unit, a comparator and its number, a month
# and its day, hours and their minutes
UNIT = "(?:" + "|".join(sorted(map(re.escape, units.UNIT_WORDS), key=len, reverse=True)) + r")(?!\w)"
LOOSE = re.compile(rf"\d {UNIT}|[<>≤≥] \d|\b(?:{'|'.join(units.MONTHS)}) \d|\bh \d")
SPAN = re.compile(r'<span class="whole">([^<]*)</span>')


def widths_of(bounds):
    """One canonical value for each count of digits between the bounds, the widest of each: tabular figures are all
    one width, so a value's width is its count of digits."""
    low, high = bounds
    out = {low, high}
    top = 9
    while top < high:
        if top > low:
            out.add(top)
        top = top * 10 + 9
    return sorted(out)


def values(mid, sysname):
    """Every width of `mid`'s value the engine prints in `sysname`."""
    shown = {units.value_text(mid, v, sysname) for v in widths_of(dictionary.get(mid)["bounds"])}
    if mid == "sleep_total":
        shown |= {units.hours_minutes(m) for m in (59, 599, 1079)}
    return sorted(shown)


def bp_values():
    """Every width of the blood-pressure row's average: two or three digits each side, or one side missing."""
    out = set()
    for s in widths_of(dictionary.get("bp_systolic")["bounds"]):
        for d in widths_of(dictionary.get("bp_diastolic")["bounds"]):
            out |= {views_add._bp_pair(s, d), views_add._bp_pair(s, None), views_add._bp_pair(None, d)}
    return sorted(out)


def dates():
    """Every date's width: each month's two-digit day this year and another, an old one in the bold, and a night
    in a zone of its own."""
    today = dt.date(2026, 10, 30)
    out = []
    for month in range(1, 13):
        for year in (2026, 2025):
            text = units.date_text(dt.date(year, month, 28), "us", today)
            out += [text, export.OldDate(text)]
    zone = night_zone.said(dt.timedelta(hours=-9, minutes=-30))
    return out + [f"Oct 28 ({zone})", f"Oct 28 ({night_zone.said(dt.timedelta(hours=5, minutes=45))})"]


def daily_rows(sysname):
    """{label: (every value it prints, its ideal)} of Daily's rows."""
    rows = {}
    for mid in views_add.DAILY:
        rows[dictionary.get(mid)["label"]] = (values(mid, sysname), daily.ideal_text(mid))
    rows["Blood pressure"] = (bp_values(), daily.bp_ideal_text())
    return rows


def fitness_rows(sysname):
    rows = {}
    for mid in dictionary.ids_in("fitness"):
        best = units.value_text(mid, dictionary.ideal_value(mid, ideal.MALE), sysname)
        rows[dictionary.get(mid)["label"]] = (values(mid, sysname), best)
    return rows


def widest(texts, look):
    return max(texts, key=lambda t: pdf_type.width(t, look, export.CELL_PT))


def narrowest(texts, look):
    return min(texts, key=lambda t: pdf_type.width(t, look, export.CELL_PT))


def sections(daily_cells, fitness_cells, daily_date, fitness_date):
    """Daily and Fitness as the export builds them, each row's value from the given cells."""
    d = [[label, value, daily_date, best] for label, (value, best) in daily_cells.items()]
    f = [[label, value, fitness_date, best] for label, (value, best) in fitness_cells.items()]
    return export.section("Daily", DAILY_HEAD, d), export.section("Fitness", FITNESS_HEAD, f)


def every_shape():
    """Daily and Fitness at every width the record can print: each metric's each width, the others all at their widest
    or all at their narrowest, with each date's width."""
    for sysname in SYSTEMS:
        rows = {"Daily": daily_rows(sysname), "Fitness": fitness_rows(sysname)}
        for pick in (widest, narrowest):
            base = {k: {lab: (pick(v, "bold"), best) for lab, (v, best) in r.items()} for k, r in rows.items()}
            for title, r in rows.items():
                for label, (shown, best) in r.items():
                    for value in shown:
                        cells = {k: dict(v) for k, v in base.items()}
                        cells[title][label] = (value, best)
                        for when in (widest(dates(), "bold"), narrowest(dates(), "regular"), dates()[-1]):
                            yield sysname, sections(cells["Daily"], cells["Fitness"], when, when)


def breakable(html):
    """The page's text with each space a line can't break at, inside a span, as "_"."""
    held = SPAN.sub(lambda m: m.group(1).replace(" ", "_"), html)
    return re.sub(r"<[^>]+>", "", held).replace("&lt;", "<").replace("&gt;", ">")


class HeldTest(unittest.TestCase):
    def test_a_number_keeps_its_unit(self):
        for text in ("44 mL/kg/min", "126/79 mmHg", "58 bpm", "8 s", "209.4 lb", "7–9 h"):
            with self.subTest(text=text):
                self.assertEqual(len(export.pieces(text)), 1)

    def test_a_comparator_keeps_its_number(self):
        self.assertEqual(len(export.pieces("< 120/80 mmHg")), 1)
        self.assertEqual(len(export.pieces("≥ 8,000")), 1)
        self.assertEqual(len(export.pieces("≤ 60 bpm")), 1)

    def test_a_month_keeps_its_day_and_hours_their_minutes(self):
        self.assertEqual(export.pieces("Oct 10, 2025"), ["Oct 10,", "2025"])
        self.assertEqual(export.pieces("Oct 28 (UTC+9)"), ["Oct 28", "(UTC+9)"])
        self.assertEqual(len(export.pieces("7 h 10 min")), 1)

    def test_words_stay_places_to_break(self):
        self.assertEqual(export.pieces("Your own trend"), ["Your", "own", "trend"])
        self.assertEqual(export.pieces("Resting heart rate"), ["Resting", "heart", "rate"])

    def test_no_line_breaks_inside_a_held_piece(self):
        self.assertRegex(export.CSS, r"span\.whole \{[^}]*white-space: nowrap")

    def test_a_piece_wider_than_its_column_stays_a_place_to_break(self):
        """Held whole, it would run into the next column; left as words, it wraps inside its own."""
        self.assertEqual(export._html_text("44 mL/kg/min", "bold", 30), "44 mL/kg/min")

    def test_the_text_keeps_a_plain_space(self):
        """A search for "44 mL/kg/min" in the PDF finds it: the span holds it, never a joiner."""
        cell = export._html_text("44 mL/kg/min", "bold", 100)
        self.assertEqual(cell, '<span class="whole">44 mL/kg/min</span>')
        self.assertNotIn("⁠", export._html_text("7–9 h", "regular", 100))


class WidthTest(unittest.TestCase):
    def test_every_character_the_record_s_halves_print_is_measured(self):
        for sysname in SYSTEMS:
            for rows in (daily_rows(sysname), fitness_rows(sysname)):
                for label, (shown, best) in rows.items():
                    for text in [label, best, *shown, *DAILY_HEAD, *FITNESS_HEAD, *dates()]:
                        unmeasured = {c for c in text if c not in face_widths.MEASURED and c != pdf_type.UNSEEN}
                        self.assertFalse(unmeasured, text)


@unittest.skipUnless(BROWSER, "needs Chromium or Chrome")
class FaceTest(unittest.TestCase):
    """No piece a half can print is wider, kerned as the print kerns it, than the page reckons it."""

    def test_no_piece_prints_wider_than_the_page_reckons(self):
        found = set()
        for _, (d, f) in every_shape():
            for s in (d, f):
                for row in s["rows"]:
                    for i, cell in enumerate(row):
                        found |= {(p, export._look(s, i, cell)) for p in export.pieces(cell)}
        found = sorted(found)
        printed = print_widths.measure([p for p, _ in found])
        for n, (piece, look) in enumerate(found):
            with self.subTest(piece=piece, look=look):
                real = printed[look][n] * export.CELL_PT / pdf_type.EM
                self.assertLessEqual(real, pdf_type.width(piece, look, export.CELL_PT) + 1e-9)


class EveryWidthTest(unittest.TestCase):
    """Across every value width the record can print, both unit systems, every date's width: each half's columns
    fill it, and every piece fits the room of its column, in a half or across the page."""

    def test_no_piece_is_wider_than_its_column(self):
        seen = {"pair": 0, "alone": 0}
        for sysname, (d, f) in every_shape():
            placed = export._pairs([d, f])
            kind = "pair" if isinstance(placed[0], tuple) else "alone"
            seen[kind] += 1
            halves = [{**s, "kind": "pair"} for s in placed[0]] if kind == "pair" else [d, f]
            width = HALF if kind == "pair" else export.WIDTH_PT
            for s in halves:
                rooms = export._rooms(s, width)
                if kind == "pair":
                    self.assertAlmostEqual(sum(export.pair_columns(s)), HALF, places=6)
                for row in s["rows"]:
                    for i, cell in enumerate(row):
                        for piece in export.pieces(cell):
                            got = pdf_type.width(piece, export._look(s, i, cell), export.CELL_PT)
                            self.assertLessEqual(got, rooms[i] + 1e-9, (sysname, kind, s["title"], cell))
        # both outcomes happen: the halves sit side by side where they fit, and take the full width where they don't
        self.assertGreater(seen["pair"], 0)
        self.assertGreater(seen["alone"], 0)

    def test_no_line_can_break_between_a_number_and_its_unit(self):
        for sysname, (d, f) in every_shape():
            placed = export._pairs([d, f])
            halves = [{**s, "kind": "pair"} for s in placed[0]] if isinstance(placed[0], tuple) else [d, f]
            for s in halves:
                html = "\n".join(export._html_piece(s))
                loose = LOOSE.findall(breakable(html))
                self.assertEqual(loose, [], (sysname, s["title"]))

    def test_a_row_s_height_holds_its_widest_cell(self):
        """The page reckons a half's rows by the face's own widths: a row is as tall as its cell with the most lines."""
        for _, (d, f) in every_shape():
            placed = export._pairs([d, f])
            if not isinstance(placed[0], tuple):
                continue
            for s in ({**h, "kind": "pair"} for h in placed[0]):
                cols = export.pair_columns(s)
                for row in s["rows"]:
                    lines = [
                        export._fitted_lines(c, export._look(s, i, c), export._room(cols, i)) for i, c in enumerate(row)
                    ]
                    self.assertEqual(export._row_pt(s, row, HALF), export.ROW_PT * max(lines))


class OwnersLayoutTest(unittest.TestCase):
    """His shape keeps Daily beside Fitness on one page: Daily on his own shares, Fitness's value column widened for
    "44 mL/kg/min" from the room its label and date leave."""

    def halves(self, home):
        pieces = [p for page in export.paginate(test_record_pdf.doc_of(home)) for p in page]
        pair = next((p["pair"] for p in pieces if "pair" in p), None)
        self.assertIsNotNone(pair, "Daily and Fitness are not side by side")
        return pair

    def test_daily_keeps_his_shares_and_fitness_widens_its_value(self):
        daily_half, fitness_half = self.halves(test_record_pdf.owners_shape())
        self.assertEqual(export.pair_columns(daily_half), [HALF * share for share in export.PAIR_SHARES])
        cols = export.pair_columns(fitness_half)
        self.assertGreater(cols[1], HALF * export.PAIR_SHARES[1])
        self.assertLess(cols[0], HALF * export.PAIR_SHARES[0])

    def test_with_blood_pressure_too(self):
        """The stranger's record of round 51: Health Connect's 126/79 beside a VO₂ max of 45."""
        daily_half, fitness_half = self.halves(bp_home(126, 79))
        self.assertIn("Blood pressure", [r[0] for r in daily_half["rows"]])
        for s in (daily_half, fitness_half):
            rooms = export._rooms(s, HALF)
            for row in s["rows"]:
                for i, cell in enumerate(row):
                    self.assertLessEqual(export._widest(cell, export._look(s, i, cell), export.CELL_PT), rooms[i])

    def test_his_record_stays_one_page(self):
        self.assertEqual(len(export.paginate(test_record_pdf.doc_of(test_record_pdf.owners_shape()))), 1)


def bp_home(systolic, diastolic):
    """The owner's shape with 30 days of blood pressure."""
    home = test_record_pdf.owners_shape()
    path = os.path.join(home, "index.jsonl")
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    rows += days("bp_systolic", [systolic] * 30) + days("bp_diastolic", [diastolic] * 30)
    helpers.write_index(home, rows)
    return home


def lines_of(pdf):
    """Each printed line's words, left to right, from pdftotext's boxes: a line is the words sharing a top."""
    boxes = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True).stdout
    found = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>', boxes)
    lines = {}
    for x, y, word in found:
        lines.setdefault(round(float(y), 1), []).append((float(x), word.replace("&lt;", "<").replace("&gt;", ">")))
    return ["".join(w for _, w in sorted(words)) for words in lines.values()]


@unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium or Chrome")
class RealPrintTest(unittest.TestCase):
    """The print itself: each held piece of each half's cells is found whole on one printed line."""

    def assert_whole(self, home, paired):
        doc = test_record_pdf.doc_of(home)
        pages = export.paginate(doc)
        self.assertEqual(any("pair" in p for page in pages for p in page), paired)
        out, _, _ = real_print(home)
        lines = lines_of(out["pdf"])
        shown = [s for s in doc["summary"] if s["title"] in ("Daily", "Fitness")]
        checked = 0
        for s in shown:
            for row in s["rows"]:
                for cell in row[1:]:
                    for piece in export.pieces(cell):
                        if not export.BREAKS_INSIDE.search(piece):
                            continue
                        whole = "".join(piece.replace(units.WORD_JOINER, "").split())
                        self.assertTrue(any(whole in line for line in lines), (piece, lines))
                        checked += 1
        self.assertGreater(checked, 8)

    def test_side_by_side_every_number_keeps_its_unit(self):
        self.assert_whole(bp_home(126, 79), paired=True)

    def test_too_wide_for_a_half_each_takes_the_page(self):
        self.assert_whole(bp_home(158, 101), paired=False)


if __name__ == "__main__":
    unittest.main()
