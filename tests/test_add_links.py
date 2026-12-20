"""D186: Add a document's two quiet links, offscreen with real clicks through tools/add-bench.sh. The steps are
the card's own rows, the ones onboarding paints, so the two can never drift apart."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_coach import text_of

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
HOW = "How to export Apple Health, Health Auto Export, Health Connect or WHOOP"


def bench(**env):
    sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
    run = [os.path.join(helpers.REPO, "tools", "add-bench.sh"), sample]
    out = subprocess.run(run, check=True, capture_output=True, text=True, env={**os.environ, **env}).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


class OneSourceTest(unittest.TestCase):
    def test_both_views_paint_the_steps_with_one_component(self):
        for view in ("Onboarding", "AddPicker"):
            qml = text_of("qml", "views", f"{view}.qml")
            self.assertIn("ExportSteps {", qml, view)
            self.assertIn("onboarding.add_exports" if view == "AddPicker" else "root.facts.exports", qml, view)

    def test_no_view_keeps_steps_of_its_own(self):
        for view in ("Onboarding", "AddPicker"):
            self.assertNotIn("(index + 1)", text_of("qml", "views", f"{view}.qml"), view)

    def test_the_sentence_on_documents_stays(self):
        self.assertIn("Any health document works: a lab report, visit note", text_of("qml", "views", "AddPicker.qml"))


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/add-bench.sh)",
)
class LinksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = bench()

    def test_the_links_read_as_decided(self):
        self.assertEqual(self.m["how_text"], f"{HOW} ›")
        self.assertEqual(self.m["reads_text"], "What Vitruvian reads ›")

    def test_a_screen_reader_gets_them_without_the_arrow(self):
        self.assertEqual(self.m["how_name"], "How to export Apple Health, Health Auto Export, Health Connect or WHOOP")
        self.assertEqual(self.m["reads_name"], "What Vitruvian reads")

    def test_the_steps_wait_for_the_click(self):
        self.assertEqual(self.m["rest_steps_shown"], "false")

    def test_the_click_opens_the_cards_own_steps(self):
        self.assertEqual(self.m["open_steps_shown"], "true")
        self.assertEqual(self.m["open_match_card"], "true")
        # each title, the three Apple steps (D192), Health Auto Export's five (round 77), Health Connect's four (D198)
        # and WHOOP's three (round 28)
        self.assertEqual(self.m["open_lines"], "19")

    def test_both_exports_show(self):
        self.assertEqual(
            self.m["open_titles"],
            "iPhone: Apple Health export (export.zip) / iPhone: Health Auto Export (JSON) / "
            "Android: Health Connect export (Health Connect.zip) / WHOOP: data export (the zip WHOOP emails you)",
        )

    def test_an_open_link_says_so_and_closes(self):
        self.assertEqual(self.m["open_text"], f"{HOW} ⌄")
        self.assertEqual(self.m["closed_steps_shown"], "false")

    def test_what_vitruvian_reads_opens_definitions_at_labs(self):
        self.assertEqual(self.m["reference_view"], "reference")
        self.assertEqual(self.m["labs_found"], "true")
        self.assertEqual(self.m["labs_top"], "0")

    def test_back_returns_to_add_a_document(self):
        self.assertEqual(self.m["back_view"], "add")


class RefusalRoomTest(unittest.TestCase):
    """Round 25: "An import is already running. Add this one when it finishes." was cut at the right edge; the
    result beside a file's Add takes exactly the room the row leaves, never a floor past a narrow window's edge."""

    def test_the_room_is_what_the_row_leaves(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "AddPicker.qml"), encoding="utf-8") as f:
            qml = f.read()
        # and what "Added Oct 20" takes on a row that says it (round 74)
        taken = "action.width - root.nameWidth - root.dateWidth - (added.visible ? added.width + doc.spacing : 0)"
        self.assertIn(f"room: column.width - {taken} - 3 * doc.spacing", qml)
        self.assertNotIn("Math.max(Style.space(200), column.width", qml)


if __name__ == "__main__":
    unittest.main()
