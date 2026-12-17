"""The record PDF (Records' Save PDF) on one page when it fits (the owner, 2026-11-15, with his own two-page
PDF: "should we also make this a 1 page like the workout plan?"). His page 1 ended half empty because Tape moved whole
to page 2; Body repeated Tape's waist; Body history printed 12 near-empty rows of sites measured once, with empty
columns; and a label was cut ("Body fat (estimate from your …"). Now the record flows as one document, no section
repeats another's numbers, Body history keeps the measures with more than one reading and the dates that hold one,
Daily sits beside Fitness where both are short, a long table breaks between rows with its column heads repeated, and
no cell is ever cut: it wraps. A record with labs and a long history may take more pages; no value is dropped. Every
value is synthetic."""

import json
import os
import re
import shutil
import tempfile
import unittest

import helpers
import scenarios
import test_export
from scenarios import d
from test_daily_ideals import days
from test_export_pdf import BROWSER, real_print, squash
from vitruvian import export, pdf_type


def owners_shape():
    """His shape, his row counts: no labs, 4 daily, 4 fitness, 13 tape sites, 6 check-in dates with 2 measures
    repeated (weight and waist), every other site measured once."""
    rows = scenarios.height_only() + scenarios.full_tape(scenarios.H74, 1.04, 30)
    for n, back in enumerate((0, 6, 12, 18, 24, 30)):
        rows.append(helpers.entry("weight", 95.0 + n * 0.4, d(back), "checkin"))
        rows.append(helpers.entry("waist", 96.0 + n * 0.3, d(back), "checkin"))
    rows += days("resting_hr", [58] * 30) + days("hrv_sdnn", [49] * 30)
    rows += days("sleep_total", [430] * 30) + days("steps", [8800] * 30)
    for metric, value in (("vo2max", 44.0), ("pushups", 32.0), ("one_leg_stand", 8.0), ("sit_to_stand", 12.0)):
        rows.append(helpers.entry(metric, value, d(20), "checkin"))
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "owner")
    os.makedirs(home)
    helpers.write_index(home, rows)
    return home


def doc_of(home):
    """The export's own document, as Save PDF builds it."""
    import datetime as dt
    import types

    from vitruvian import verbs_export
    from vitruvian.store import Store

    now = dt.datetime(2026, 10, 30, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))
    ctx = types.SimpleNamespace(
        store=Store(home), env=dict(os.environ), sys="us", today=scenarios.TODAY, now=now, agent="claude"
    )
    return verbs_export.document(ctx)


def raw_text(home):
    """The real print's text in reading order, a wrapped cell's lines together."""
    import subprocess

    out, info, _ = real_print(home)
    pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    text = subprocess.run(["pdftotext", "-raw", out["pdf"], "-"], capture_output=True, text=True).stdout
    return pages, squash(text)


class OwnersShapeTest(unittest.TestCase):
    def test_it_fits_one_page(self):
        self.assertEqual(len(export.paginate(doc_of(owners_shape()))), 1)

    def test_no_section_repeats_another(self):
        doc = doc_of(owners_shape())
        body = next(s for s in doc["summary"] if s["title"] == "Body")
        self.assertNotIn("Waist", [r[0] for r in body["rows"]])

    def test_history_keeps_only_what_repeats(self):
        history = next(s for s in doc_of(owners_shape())["history"] if s["title"] == "Body history")
        self.assertEqual([r[0] for r in history["rows"]], ["Weight", "Waist"])
        for row in history["rows"]:
            self.assertTrue(all(cell for cell in row[1:]), row)

    @unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium or Chrome")
    def test_the_real_print_is_one_page_and_holds_every_cell(self):
        home = owners_shape()
        text = test_export.markdown(home)
        pages, everything = raw_text(home)
        self.assertEqual(pages, 1)
        for row in test_export.md_rows(text):
            for cell in row:
                self.assertIn(squash(cell), everything)


class FullRecordTest(unittest.TestCase):
    def test_a_long_record_breaks_cleanly(self):
        doc = doc_of(test_export.overflow_home())
        pages = export.paginate(doc)
        self.assertGreater(len(pages), 1)
        # no page but the last more than a quarter empty, and every continued piece keeps its column heads
        for n, pieces in enumerate(pages[:-1]):
            used = sum(p["height"] if "pair" in p else export._height(p) for p in pieces)
            room = export.BODY_PT - (export.HEADER_PT if n == 0 else 0)
            with self.subTest(page=n + 1):
                self.assertGreaterEqual(used, 0.75 * room, (used, room))
        for pieces in pages:
            for p in pieces:
                if p.get("continued") and not p.get("inline"):
                    self.assertEqual(
                        p["head"],
                        next(
                            s["head"]
                            for s in doc["history"] + doc["summary"]
                            if s["title"] + export.CONTINUED == p["title"]
                        ),
                    )

    @unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium or Chrome")
    def test_no_cell_is_cut(self):
        home = test_export.overflow_home()
        text = test_export.markdown(home)
        _, everything = raw_text(home)
        for row in test_export.md_rows(text):
            for cell in row:
                self.assertIn(squash(cell), everything)
        self.assertNotIn("…", everything)


def zone_home():
    """The owner's shape with each night slept in Tokyo (round 51): Health's Daily dates its sleep "Oct 29 (UTC+9)"
    wherever the suite runs, since no computer zone here is UTC+9."""
    home = owners_shape()
    path = os.path.join(home, "index.jsonl")
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    for e in rows:
        if e["metric"] == "sleep_total":
            e["zone"] = "+09:00"
    helpers.write_index(home, rows)
    return home


class ZoneDateTest(unittest.TestCase):
    """Round 51, a stranger's first Save PDF: side by side with Fitness, Daily's Date column held "Nov 28" and no more,
    so a night's date with its zone printed as "Nov 28", "(UTC−5" and ")" on three lines. A half holds every piece of
    its cells whole, its date column widened for a zone where the other columns leave the room (D459, after D458), and
    otherwise Daily and Fitness each take the full width."""

    def test_a_date_with_its_zone_stays_whole_beside_fitness(self):
        doc = doc_of(zone_home())
        dates = [r[2] for s in doc["summary"] if s["title"] == "Daily" for r in s["rows"]]
        self.assertIn("(UTC+9)", " ".join(dates))
        halves = next(p["pair"] for page in export.paginate(doc) for p in page if "pair" in p)
        daily = next(h for h in halves if h["title"] == "Daily")
        room = export._rooms(daily, (export.WIDTH_PT - export.PAIR_GAP_PT) / 2)[2]
        for date in dates:
            for piece in export.pieces(date):
                self.assertLessEqual(pdf_type.width(piece, "regular", export.CELL_PT), room, piece)

    def test_a_half_that_cannot_hold_a_piece_takes_the_page(self):
        fits = export.section(
            "Daily", ["30-day average", "Date", "Ideal"], [["Sleep", "7 h 25 min", "Oct 28", "7–9 h"]]
        )
        wide = [["Blood pressure", "158/101 mmHg", "Oct 28 (UTC+5:30)", "< 120/80 mmHg"]]
        zone = export.section("Daily", ["30-day average", "Date", "Ideal"], wide)
        self.assertIsNotNone(export.pair_columns(fits))
        self.assertIsNone(export.pair_columns(zone))

    @unittest.skipUnless(BROWSER and shutil.which("pdftotext"), "needs Chromium or Chrome")
    def test_the_real_print_keeps_each_zone_on_one_line(self):
        import subprocess

        out, _, _ = real_print(zone_home())
        text = subprocess.run(["pdftotext", "-raw", out["pdf"], "-"], capture_output=True, text=True).stdout
        self.assertIn("(UTC+9)", text)
        self.assertNotRegex(text, r"\(UTC\+9\s*\n")


class WrapTest(unittest.TestCase):
    def test_a_long_label_takes_two_lines(self):
        s = export.section(
            "Body", ["You", "Ideal", "Gap"], [["Body fat (estimate from your waist on May 3)", "21%", "13.5%", ""]]
        )
        self.assertEqual(export._row_pt(s, s["rows"][0], export.WIDTH_PT), 2 * export.ROW_PT)


if __name__ == "__main__":
    unittest.main()
