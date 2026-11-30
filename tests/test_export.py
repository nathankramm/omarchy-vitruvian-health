"""D171, D173: the export, one engine-built document as Markdown (Copy for your agent) and as a PDF
(an HTML page a headless browser prints): a one-page summary, then the tape and a capped history.
A fake browser and a fake wl-copy stand in here; the real print is tests/test_export_pdf.py."""

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
import scenarios
from scenarios import d
from vitruvian import export, pdf_type

FAKE_BROWSER = os.path.join(helpers.FIXTURES, "fake-browser")
FAKE_COPY = os.path.join(helpers.FIXTURES, "fake-wl-copy")


def sample_home():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    return home


def overflow_home():
    """The overflow sample (D136): every lab, the longest page 1 there is."""
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "overflow")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run(
        [sys.executable, "-B", tool, home, "--overflow", "--today", "2026-10-30"], check=True, capture_output=True
    )
    return home


def pages_of(home):
    """The printed page's pages, as the engine laid them out: [(h2 titles, the page's text)]."""
    with open(printed(home)["pdf"], encoding="utf-8") as f:
        text = f.read()
    out = []
    for chunk in re.split(r'<div class="page(?: last)?">', text)[1:]:
        titles = [html.unescape(t) for t in re.findall(r"<h2>(.*?)</h2>", chunk)]
        out.append((titles, html.unescape(re.sub(r"<[^>]+>", " ", chunk))))
    return out


def ldl(value, day):
    return helpers.entry(
        "ldl_c", value, day, "document", unit="mg/dL", orig={"value": str(value), "unit": "mg/dL", "label": "LDL"}
    )


def env(**more):
    """A temporary HOME, so no export can reach the real ~/Documents."""
    fake_home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    out = {"HOME": fake_home, "VITRUVIAN_BROWSERS": FAKE_BROWSER}
    out.update(more)
    return out


def markdown(home):
    out, code = helpers.run(home, "export-copy", env=env())
    assert code == 0, out
    return out["markdown"]


def printed_html(home):
    with open(printed(home)["pdf"], encoding="utf-8") as f:
        return f.read()


def printed(home, **more):
    out, code = helpers.run(home, "export-pdf", env=env(**more))
    assert code == 0, out
    return out


def md_rows(text):
    return [[c.strip() for c in line.strip("|").split(" | ")] for line in text.splitlines() if line.startswith("| ")]


class ContentTest(unittest.TestCase):
    def test_the_summary_then_the_history_then_the_note(self):
        text = markdown(sample_home())
        heads = re.findall(r"^## (.+)$", text, re.M)
        # D173: page 1's order, then the tape; no lab in the sample has two results, so no Lab history
        self.assertEqual(heads, ["Your details", "Labs", "Daily", "Fitness", "Body", "Tape", "Body history"])
        self.assertTrue(text.startswith("# Vitruvian · Oct 30, 2026\n"))
        self.assertIn("- Height: 6′2″\n- Birth year: 1986", text)
        self.assertTrue(text.rstrip().endswith("not a medical device. The ideal is defined for men."))
        self.assertIn("Made by Vitruvian on Oct 30, 2026.", text)

    def test_the_tables_read_as_the_app(self):
        rows = md_rows(markdown(sample_home()))
        for want in (
            ["", "You", "Ideal", "Gap"],
            ["Weight, 7-day average", "200.6 lb", "206.9 lb", ""],
            # the waist is Tape's: no section repeats another's numbers (the owner, 2026-11-15)
            ["Waist", "36.3 in", "32.9 in", "3.4 in over", "110%"],
            ["", "30-day average", "Date", "Ideal"],
            ["Resting heart rate", "58 bpm", "Oct 29", "≤ 60 bpm"],
            ["Push-ups", "32", "Sep 30", "41"],
            ["", "Latest", "Date", "Lab's range"],
            ["LDL-C", "112 mg/dL", "Oct 14", "0–99"],
        ):
            self.assertIn(want, rows)

    def test_the_same_numbers_as_the_card(self):
        home = sample_home()
        card, _ = helpers.run(home, "card")
        rows = md_rows(markdown(home))
        for lab in card["health"]["labs"]:
            self.assertIn([lab["label"], lab["text"], lab["date"], lab["lab_range"]], rows)
        for r in card["health"]["daily"]:
            self.assertIn([r["label"], r["mean30"], r["date"], r["ideal"]], rows)

    def test_no_plan_and_no_raw_daily_data(self):
        text = markdown(sample_home())
        for gone in ("Bench press", "Protein", "Day 1"):
            self.assertNotIn(gone, text)
        # each daily metric once, in the summary: never a day's reading
        for daily in ("| Steps |", "| Resting heart rate |", "| Sleep |", "| Blood pressure |"):
            self.assertEqual(text.count(daily), 1, daily)
        # a weigh-in only on a day with a tape measurement or a body fat: not every daily weigh-in
        history = text.split("## Body history", 1)[1]
        self.assertEqual(history.count("| Weight |"), 1)

    def test_a_labs_results_by_date(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [ldl(130, "2026-03-02"), ldl(112, "2026-10-14")])
        history = markdown(home).split("## Lab history", 1)[1]
        self.assertIn("| LDL-C | 130 mg/dL | Mar 2 |", history)
        self.assertIn("| LDL-C | 112 mg/dL | Oct 14 |", history)
        self.assertLess(history.index("| LDL-C | 112 mg/dL | Oct 14 |"), history.index("| LDL-C | 130 mg/dL | Mar 2 |"))

    def test_body_history_a_column_per_day(self):
        rows = md_rows(markdown(sample_home()).split("## Body history", 1)[1])
        self.assertEqual(rows[0], ["", "Oct 29", "Oct 21", "Oct 16", "Oct 2", "Sep 18", "First"])
        # a measure with one reading is Tape's or Body's already (the owner, 2026-11-15)
        self.assertNotIn("Body fat", [r[0] for r in rows])


class CapsTest(unittest.TestCase):
    """D173: the export stays a fixed size, in the PDF and the Markdown alike."""

    def test_lab_history_only_for_two_or_more_results(self):
        home = helpers.new_home()
        hdl = helpers.entry("hdl_c", 52, "2026-10-14", "document", unit="mg/dL", orig={"value": "52", "unit": "mg/dL"})
        helpers.write_index(home, scenarios.height_only() + [ldl(130, "2026-03-02"), ldl(112, "2026-10-14"), hdl])
        history = markdown(home).split("## Lab history", 1)[1].split("## Body history", 1)[0]
        self.assertIn("| LDL-C | 112 mg/dL |", history)
        self.assertNotIn("HDL", history)

    def test_no_lab_with_two_results_no_section(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [ldl(112, "2026-10-14")])
        self.assertNotIn("Lab history", markdown(home))
        self.assertNotIn("Lab history", printed_html(home))

    def test_the_last_five_results_of_a_lab(self):
        home = helpers.new_home()
        days = [d(30 * n + 1) for n in range(7)]
        helpers.write_index(home, scenarios.height_only() + [ldl(100 + n, day) for n, day in enumerate(days)])
        history = markdown(home).split("## Lab history", 1)[1].split("## Body history", 1)[0]
        values = re.findall(r"\| LDL-C \| (\d+) mg/dL", history)
        self.assertEqual(values, ["100", "101", "102", "103", "104"])

    def test_body_history_five_check_ins_and_the_first(self):
        home = helpers.new_home()
        tape = [helpers.entry("waist", 100.0 - n, d(14 * n + 1)) for n in range(8)]
        helpers.write_index(home, scenarios.height_only() + tape)
        text = markdown(home).split("## Body history", 1)[1]
        rows = md_rows(text)
        self.assertEqual(rows[0], ["", "Oct 29", "Oct 15", "Oct 1", "Sep 17", "Sep 3", "First"])
        self.assertIn("First is Jul 23, your first check-in.", text)
        self.assertEqual(len(rows[1]), 7)
        self.assertEqual(rows[1][-1], "36.6 in")

    def test_five_check_ins_or_fewer_have_no_first(self):
        home = helpers.new_home()
        tape = [helpers.entry("waist", 100.0 - n, d(14 * n + 1)) for n in range(5)]
        helpers.write_index(home, scenarios.height_only() + tape)
        rows = md_rows(markdown(home).split("## Body history", 1)[1])
        self.assertEqual(rows[0], ["", "Oct 29", "Oct 15", "Oct 1", "Sep 17", "Sep 3"])


class PagesTest(unittest.TestCase):
    """D173: page 1 is the summary, on one page; the rest is laid out by the engine."""

    def test_page_one_fits_the_overflow_sample(self):
        pages = pages_of(overflow_home())
        titles, text = pages[0]
        # the summary whole on page 1, and the history after it where there is room (round 34)
        self.assertEqual(titles[:5], ["Your details", "Labs", "Daily", "Fitness", "Body"])
        self.assertIn("Fat to lose", text)
        self.assertIn("Muscle to build", text)
        # every lab is on it (the overflow sample has 17)
        self.assertEqual(text.count("Lab's range"), 1)
        # Tape goes on between rows onto page 2, its column heads repeated (round 34)
        self.assertIn(pages[1][0][0], ("Tape", "Tape (continued)"))

    def test_the_history_follows_on_page_one_where_it_has_room(self):
        """The owner, 2026-11-15: page 1 ended half empty because Tape moved whole to page 2."""
        pages = pages_of(sample_home())
        self.assertEqual(pages[0][0][:6], ["Your details", "Labs", "Daily", "Fitness", "Body", "Tape"])

    def test_no_page_numbers_and_the_end_on_the_last(self):
        """D195: no page numbers, as on the plan's page; the date made and the wellness note end the record."""
        pages = pages_of(overflow_home())
        self.assertGreater(len(pages), 1)
        for _, text in pages:
            self.assertNotRegex(text, r"Page \d+ of \d+")
        self.assertIn("Made by Vitruvian on", pages[-1][1])
        self.assertEqual(export.BODY_PT, export.PAGE_PT)

    def test_page_one_opens_with_the_plans_header(self):
        """D195: the brand line, the mark in the accent and the app's name; "Your record" with the date on its
        baseline over a heavy rule, in the height page 1 keeps for it."""
        with open(printed(sample_home())["pdf"], encoding="utf-8") as f:
            page = f.read()
        first = re.split(r'<div class="page(?: last)?">', page)[1]
        self.assertTrue(first.lstrip().startswith('<div class="head">\n<p class="brand"><svg class="mark"'), first[:80])
        self.assertIn(f'fill="{pdf_type.ACCENT}"/></svg>Vitruvian</p>', first)
        self.assertIn('<div class="top"><h1>Your record</h1><p class="date">Oct 30, 2026</p></div>', first)
        self.assertIn(f"div.top::after {{ {pdf_type.rule('bottom', 1.25, pdf_type.INK)} }}", page)
        self.assertIn(f"div.head {{ height: {export.HEADER_PT}pt; }}", page)
        self.assertEqual(export._Pages().left, export.PAGE_PT - export.HEADER_PT)
        self.assertEqual(page.count('<div class="head">'), 1)

    def test_a_table_continued_repeats_its_heading(self):
        home = helpers.new_home()
        labs = [ldl(100 + n, d(7 * n + 1)) for n in range(5)]
        others = []
        for mid in ("hdl_c", "apob", "triglycerides", "total_cholesterol", "non_hdl_c", "hba1c", "tsh", "ferritin"):
            others += [helpers.entry(mid, 50 + n, d(7 * n + 1), "document", unit="mg/dL") for n in range(5)]
        tape = [helpers.entry("waist", 100.0 - n, d(14 * n + 1)) for n in range(8)]
        helpers.write_index(home, scenarios.height_only() + labs + others + tape)
        pages = pages_of(home)
        titles = [t for page in pages for t in page[0]]
        self.assertIn("Lab history", titles)
        self.assertIn("Lab history (continued)", titles)
        cont = next(n for n, page in enumerate(pages) if "Lab history (continued)" in page[0])
        self.assertEqual(pages[cont][0][0], "Lab history (continued)")
        self.assertIn("Lab history", pages[cont - 1][0])
        # the continued table repeats its column heads
        self.assertIn("Lab's range", pages[cont][1])


class PdfTest(unittest.TestCase):
    def test_the_pdf_holds_the_markdowns_numbers(self):
        home = sample_home()
        text = markdown(home)
        out = printed(home)
        with open(out["pdf"], encoding="utf-8") as f:
            # a span holds a piece of a line whole (D459) and adds no space
            page = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</?span[^>]*>", "", f.read())))
        for row in md_rows(text):
            for cell in row:
                self.assertIn(cell, page)
        self.assertNotIn("Print › Save as PDF", page)

    def test_names_add_a_number_the_same_day(self):
        home = sample_home()
        names = [printed(home)["name"] for _ in range(3)]
        self.assertEqual(
            names, ["Vitruvian 2026-10-30.pdf", "Vitruvian 2026-10-30 2.pdf", "Vitruvian 2026-10-30 3.pdf"]
        )
        out = printed(home)
        self.assertEqual(out["text"], f"Saved Vitruvian 2026-10-30 4.pdf in {out['folder']} \u203a")

    def test_a_test_or_a_sample_keeps_its_exports_in_its_folder(self):
        home = sample_home()
        out = printed(home)
        self.assertEqual(os.path.dirname(out["pdf"]), os.path.join(home, "exports"))
        self.assertEqual(os.stat(out["pdf"]).st_mode & 0o777, 0o600)

    def test_the_print_reaches_no_network(self):
        out = printed(sample_home())
        with open(out["pdf"] + ".argv", encoding="utf-8") as f:
            argv = f.read().split("\n")
        for flag in (
            "--headless",
            "--disable-background-networking",
            "--disable-component-update",
            "--no-pdf-header-footer",
        ):
            self.assertIn(flag, argv)
        self.assertTrue(any(a.startswith("--user-data-dir=") for a in argv))

    def test_without_chromium_the_page_opens_to_print(self):
        out = printed(sample_home(), VITRUVIAN_BROWSERS="no-such-browser")
        self.assertIsNone(out["pdf"])
        self.assertTrue(out["html"].endswith("Vitruvian 2026-10-30.html"))
        self.assertFalse(out["opened"])
        with open(out["html"], encoding="utf-8") as f:
            page = f.read()
        self.assertIn("Print › Save as PDF", page)
        self.assertLess(page.index("Print › Save as PDF"), page.index("<h1>"))


class FolderTest(unittest.TestCase):
    def test_the_real_folder_is_documents_vitruvian(self):
        from vitruvian import store, verbs_export

        class Ctx:
            env = {"HOME": "/home/someone"}

        Ctx.store = store.Store(helpers.new_home())
        self.assertEqual(verbs_export.export_folder(Ctx), "/home/someone/Documents/Vitruvian")
        Ctx.env = {"HOME": "/home/someone", "VITRUVIAN_EXPORT_DIR": "/elsewhere"}
        self.assertEqual(verbs_export.export_folder(Ctx), "/elsewhere")


class CopyTest(unittest.TestCase):
    def test_copy_puts_the_markdown_on_the_clipboard(self):
        home = sample_home()
        clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
        out, code = helpers.run(home, "export-copy", env=env(VITRUVIAN_WL_COPY=FAKE_COPY, VITRUVIAN_CLIP_FILE=clip))
        self.assertEqual((code, out["text"], out["copied"]), (0, "Copied", True), out)
        with open(clip, encoding="utf-8") as f:
            self.assertEqual(f.read(), markdown(home))

    def test_copy_tells_the_clipboard_it_is_sensitive(self):
        """Review E7 (round 25): a clipboard manager's history keeps no copy of the record it is told is sensitive."""
        home = sample_home()
        clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
        helpers.run(home, "export-copy", env=env(VITRUVIAN_WL_COPY=FAKE_COPY, VITRUVIAN_CLIP_FILE=clip))
        with open(clip + ".args", encoding="utf-8") as f:
            self.assertEqual(f.read().split(), ["--sensitive"])


class WindowTest(unittest.TestCase):
    def test_records_has_both_actions_and_the_toast_opens_the_file(self):
        card, _ = helpers.run(sample_home(), "card")
        self.assertEqual(card["records"]["export"], {"copy": "Copy for your agent", "pdf": "Save PDF"})
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            records = f.read()
        self.assertIn('kind === "copy" ? "export-copy" : "export-pdf"', records)
        # round 18: "Saved · Open folder ›" beside the buttons; its link opens the folder
        self.assertIn('root.host.report("records", "export", "Saved", true, result.folder', records)
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            panel = f.read()
        self.assertIn('Quickshell.execDetached(["xdg-open", root.result.file]);', panel)


if __name__ == "__main__":
    unittest.main()
