"""Round 65, D512: Add a document lists health files only (an export Vitruvian reads itself, a PDF whose own text
reads as a health report, and since round 72 a picture whose name says health); everything else waits behind Show all
files."""

import datetime
import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_seamless import HAS_SHELL, NEEDS, journey

LAB = ("Lipid panel  Collected 11/02/2026", "LDL-C 104 mg/dL  Reference range 0-99", "HDL-C 52 mg/dL")
PAYSLIP = (
    "Earnings statement  Pay date 11/15/2026",
    "Gross pay 3,200.00  Hours 80.00",
    "Federal income tax 412.00",
    "Social Security 6.2%  Medicare 1.45%",
    "Health insurance (pre-tax) 120.00",
)
BENEFITS = (
    "2026 Benefits summary",
    "Preventive care covered at 100%: annual physical, cholesterol screening,",
    "blood pressure screening, diabetes screening. Deductible $1,500.",
    "Out-of-pocket maximum $4,000. Coinsurance 20%.",
)
WHOOP_SLEEPS = "Cycle start time,Cycle end time,Cycle timezone,Sleep onset,Wake onset,Asleep duration (min)\n"
DAY = 24 * 3600
# the engine's today in every helpers.run: a file's age is counted from it
NOON = datetime.datetime(2026, 10, 30, 12).timestamp()


def folder(*files):
    """A synthetic downloads folder: each (name, write, days old)."""
    downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    for at, (name, write, days) in enumerate(files):
        path = os.path.join(downloads, name)
        write(path)
        # a second apart, so the list's order is the files' own
        when = NOON - days * DAY - at
        os.utime(path, (when, when))
    return downloads


def text(body):
    def write(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)

    return write


def pdf(lines, cmap=False):
    return lambda path: helpers.write_pdf(path, lines, cmap=cmap)


def photo(path):
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")


def apple_export(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("apple_health_export/export.xml", '<?xml version="1.0"?>\n<HealthData locale="en_US"/>\n')


def other_zip(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("photos/receipt.txt", "a receipt")


def listed(downloads):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    out, code = helpers.run(home, "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
    assert code == 0, out
    return [d["name"] for d in out["docs"]], [d["name"] for d in out.get("others", [])], out


class TheListTest(unittest.TestCase):
    def test_a_lab_pdf_is_listed(self):
        docs, others, _ = listed(folder(("lipids.pdf", pdf(LAB), 3)))
        self.assertEqual((docs, others), (["lipids.pdf"], []))

    def test_a_lab_pdf_whose_text_only_its_font_map_reads_is_listed(self):
        # a browser's print: each code a glyph's number, read through the font's ToUnicode map
        docs, _, _ = listed(folder(("printed.pdf", pdf(LAB, cmap=True), 3)))
        self.assertEqual(docs, ["printed.pdf"])

    def test_a_payslip_and_a_benefits_summary_wait_behind_show_all(self):
        files = (("payslip.pdf", pdf(PAYSLIP), 1), ("benefits.pdf", pdf(BENEFITS, cmap=True), 2))
        docs, others, _ = listed(folder(*files, ("lab.pdf", pdf(LAB), 3)))
        self.assertEqual((docs, others), (["lab.pdf"], ["payslip.pdf", "benefits.pdf"]))

    def test_with_no_health_file_nothing_is_listed(self):
        """Add shows no list at all (round 78, item 106): Choose files… and a drop take any file."""
        files = (("payslip.pdf", pdf(PAYSLIP), 1), ("benefits.pdf", pdf(BENEFITS, cmap=True), 2))
        docs, others, out = listed(folder(*files))
        self.assertEqual((docs, others), ([], []))
        self.assertNotIn("none", out)

    def test_a_whoop_file_is_listed_by_its_name_or_its_header(self):
        files = (("sleeps.csv", text(WHOOP_SLEEPS), 1), ("my-sleep.csv", text(WHOOP_SLEEPS), 2))
        docs, _, _ = listed(folder(*files, ("budget.csv", text("month,rent\nJan,1200\n"), 3)))
        self.assertEqual(docs, ["sleeps.csv", "my-sleep.csv"])

    def test_every_whoop_file_name_is_listed(self):
        names = ("physiological_cycles.csv", "sleeps.csv", "workouts.csv", "journal_entries.csv")
        docs, _, _ = listed(folder(*((n, text("a,b\n"), 1) for n in names)))
        self.assertEqual(docs, list(names))

    def test_an_export_zip_is_listed_by_what_it_holds_and_another_zip_is_not(self):
        files = (("renamed.zip", apple_export, 1), ("receipts.zip", other_zip, 2))
        docs, others, _ = listed(folder(*files))
        self.assertEqual((docs, others), (["renamed.zip"], ["receipts.zip"]))

    def test_a_text_or_markdown_file_is_never_listed(self):
        files = (("labs.txt", text("LDL 104 mg/dL\nHDL 52 mg/dL\n"), 1), ("notes.md", text("# LDL 104 mg/dL\n"), 2))
        docs, others, _ = listed(folder(*files, ("lab.pdf", pdf(LAB), 3)))
        self.assertEqual((docs, others), (["lab.pdf"], ["labs.txt", "notes.md"]))

    def test_a_photo_named_for_health_is_listed_however_old_and_an_ordinary_one_is_not(self):
        # round 72: a photo's name says whether it is one, never its age (tests/test_add_list_added.py)
        files = (("new.jpg", photo, 1), ("lab-report.jpg", photo, 13), ("blood-panel.png", photo, 40))
        docs, others, _ = listed(folder(*files))
        self.assertEqual((docs, others), (["lab-report.jpg", "blood-panel.png"], ["new.jpg"]))

    def test_a_scan_is_taken_as_a_photo_is(self):
        files = (("scan-new.pdf", helpers.write_scan, 2), ("scan-old.pdf", helpers.write_scan, 30))
        docs, others, _ = listed(folder(*files))
        self.assertEqual((docs, others), (["scan-new.pdf"], ["scan-old.pdf"]))

    def test_an_empty_folder_lists_nothing(self):
        docs, others, out = listed(folder())
        self.assertEqual((docs, others, out.get("none")), ([], [], None))

    def test_a_hidden_file_and_a_download_still_running_are_in_neither_list(self):
        files = ((".lab.pdf", pdf(LAB), 1), ("lab.pdf.crdownload", pdf(LAB), 1), ("lab.pdf", pdf(LAB), 2))
        docs, others, _ = listed(folder(*files))
        self.assertEqual((docs, others), (["lab.pdf"], []))

    def test_an_old_iphone_photo_is_not_counted(self):
        files = (("IMG_1.HEIC", photo, 1), ("IMG_2.HEIC", photo, 40))
        _, _, out = listed(folder(*files))
        self.assertTrue(out["unlisted"].startswith("1 iPhone photo (HEIC) isn't listed."), out["unlisted"])

    def test_the_five_newest_health_files_and_the_rest_unread(self):
        """Five since round 78 (item 106): Choose files… and a drop take any other."""
        labs = [(f"lab-{i:02d}.pdf", pdf(LAB), 1) for i in range(7)]
        docs, others, _ = listed(folder(*labs))
        self.assertEqual(docs, [f"lab-{i:02d}.pdf" for i in range(5)])
        self.assertEqual(others, ["lab-05.pdf", "lab-06.pdf"])


def signals(text):
    from vitruvian import health_files  # named here, so the rest of this module runs on a tree from before it

    return health_files.signals(text)


def reads_as_report(text):
    from vitruvian import health_files

    return health_files.reads_as_report(health_files.signals(text))


class TheSignalsTest(unittest.TestCase):
    """The signals come from the dictionary's labs: a value in a lab unit, a lab's range, a lab's name (D512)."""

    def test_a_value_in_a_lab_unit_and_a_name(self):
        self.assertTrue(reads_as_report("TSH 2.10 mIU/L"))

    def test_a_name_alone_is_not_a_report(self):
        self.assertFalse(reads_as_report("Your plan covers cholesterol screening and an annual TSH test."))

    def test_a_unit_alone_is_not_a_report(self):
        self.assertFalse(reads_as_report("Dose: 5 mg/dL"))

    def test_a_percent_is_any_document_s(self):
        self.assertEqual(signals("Medicare 1.45% Social Security 6.2%"), set())

    def test_a_range_shown_in_pieces_is_read_whole(self):
        self.assertIn("range", signals("Refer ence range 0-99"))

    def test_a_unit_needs_its_number(self):
        self.assertNotIn("unit:mg/dl", signals("LDL (mg/dL)"))


SHOW_ALL = """
        { wait: "Show all files ›" },
        function () {
            rig.say("before", rig.allNamed("add-file").length);
            rig.clickItem(rig.byName("add-show-all"));
        },
        { wait: "Show all files ⌄" },
        function () {
            var names = [];
            rig.allNamed("add-file").forEach(function (r) {
                rig.each(r, function (it) { if (it.text && it.text.indexOf(".") > 0) names.push(it.text); });
            });
            rig.say("after", names.join("|"));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheWindowTest(unittest.TestCase):
    def test_show_all_files_opens_the_rest_under_the_health_files(self):
        downloads = folder(("payslip.pdf", pdf(PAYSLIP), 1), ("lipids.pdf", pdf(LAB), 2), ("notes.md", text("x"), 3))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        m = journey(home, "add", SHOW_ALL, env={"VITRUVIAN_DOWNLOADS": downloads})
        self.assertEqual((m["before"], m["after"]), ("1", "lipids.pdf|payslip.pdf|notes.md"))


class TheDropTakesAnyFileTest(unittest.TestCase):
    def test_a_payslip_still_goes_when_added_by_hand(self):
        # the list only offers; Add and a drop take any document, as before (D512)
        downloads = folder(("payslip.pdf", pdf(PAYSLIP), 1))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add", os.path.join(downloads, "payslip.pdf"))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
