"""Back up and Restore from a backup in Records, with real clicks and keys (round 34, item 5): Back up says where the
zip went in one line beside it and opens nothing; Restore from a backup lists what it found and what each holds; Restore
asks in place, Esc and No take the question back, Yes restores and says where the record before it went. The view
keeps the layout rules (D194). Offscreen, through tools/journey-bench.sh, on the standard sample."""

import os
import shutil
import tempfile
import unittest

from test_layout import RULES
from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
    { wait: "Your data" },
    function () { rig.clickItem(rig.byName("backup")); }, 1500,
    function () {
        rig.say("saved", rig.byName("backup-result").children[0].text);
        rig.clickItem(rig.byName("find-backups"));
    }, 1500,
    function () {
        rig.say("found", rig.allNamed("backup-found").length);
        var one = rig.byName("backup-found");
        rig.say("held", one ? one.children[1].text : "none");
        rig.layout("records_found");
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () {
        rig.say("asked", rig.byName("backup-ask") ? rig.byName("backup-ask").text : "none");
        rig.esc();
    }, 600,
    function () {
        rig.say("esc_closes", rig.byName("backup-ask") === null);
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () { rig.clickItem(rig.byName("backup-no")); }, 600,
    function () {
        rig.say("no_closes", rig.byName("backup-ask") === null);
        rig.clickItem(rig.byName("backup-restore"));
    }, 1200,
    function () { rig.clickItem(rig.byName("backup-yes")); }, 2500,
    function () {
        rig.say("restored", rig.byName("backup-result").children[0].text);
        rig.say("view", panel.view);
        rig.layout("records_restored");
    },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class BackupJourneyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = journey(sample(), "records", STEPS)

    def test_back_up_says_where_and_opens_nothing(self):
        self.assertRegex(
            self.m["saved"], r"^Saved as .*/exports/Vitruvian backup \d{4}-\d{2}-\d{2}\.zip\. Anyone with this file"
        )
        self.assertEqual(self.m["opened"], [])

    def test_restore_lists_what_each_holds(self):
        self.assertEqual(self.m["found"], "1")
        self.assertRegex(self.m["held"], r"^Made \w{3} \d+: [\d,]+ values from .+, 1 plan and 0 documents\.$")

    def test_it_asks_in_place_and_esc_and_no_take_it_back(self):
        asked = "Replace your record with this backup? Your record now is saved first, beside it."
        self.assertEqual(self.m["asked"], asked)
        self.assertEqual(self.m["esc_closes"], "true")
        self.assertEqual(self.m["no_closes"], "true")

    def test_yes_restores_and_says_where_the_record_before_went(self):
        said = r"^Restored the backup made \w{3} \d+\. Your record before it is saved as "
        self.assertRegex(self.m["restored"], said)
        self.assertEqual(self.m["view"], "records")
        self.assertEqual(self.m.get("saved_count"), "0")

    def test_the_layout_rules_hold(self):
        for tag in ("records_found", "records_restored"):
            for rule in RULES:
                with self.subTest(tag=tag, rule=rule):
                    self.assertEqual(self.m.get(f"layout_{tag}_{rule}"), "0")


# where the record before it went, painted whole: its own text and how many lines it takes
SAID_PATH = """
    function () {
        var p = rig.byName("result-path");
        rig.say("path_text", p ? p.text : "none");
        rig.say("path_lines", p ? p.lineCount : "none");
        rig.say("path_cut", p ? p.truncated : "none");
        if (!p) return;
        var tm = Qt.createQmlObject("import QtQuick; TextMetrics {}", rig);
        tm.font = p.font;
        tm.text = p.text;
        rig.say("path_fits", tm.advanceWidth <= rig.byName("backup-result").textRoom);
        tm.destroy();
    },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ShortAndLongFolderTest(unittest.TestCase):
    """Round 50 (R49b-6): with a short data folder, as a real ~/.local/share/vitruvian is, "Restored … saved as <path>"
    split a path that fits a line; the suite's long TMPDIRs hid it. The journey runs here at both lengths, whatever
    TMPDIR the suite has. Short: the backups in a folder as short as a real ~/Documents ("Your record before it is
    saved as ~/Documents/Vitruvian backup before restore 2026-11-29.zip."), the bench's own folder under /tmp, as
    round 49b found it. Long: the bench's folder, and the data folder and its backups in it, under a long TMPDIR of
    ordinary names."""

    @classmethod
    def setUpClass(cls):
        backups = tempfile.mkdtemp(prefix="v", dir="/tmp")
        cls.addClassCleanup(shutil.rmtree, backups, True)
        long = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), *["a-long-folder"] * 8)
        os.makedirs(long)
        cls.runs = {
            name: journey(sample(), "records", STEPS + SAID_PATH, env=env)
            for name, env in (
                ("short", {"TMPDIR": "/tmp", "VITRUVIAN_BACKUP_DIR": backups}),
                ("long", {"TMPDIR": long}),
            )
        }

    def test_the_path_is_whole_on_one_line(self):
        for name, m in self.runs.items():
            with self.subTest(folder=name):
                self.assertRegex(m["path_text"], r"/Vitruvian backup before restore \d{4}-\d{2}-\d{2}\.zip\.$")
                self.assertEqual(m.get("path_lines"), "1", m)
                self.assertTrue(m["restored"].endswith(" " + m["path_text"]), m)

    def test_a_path_that_fits_is_never_cut_and_one_that_doesnt_is_cut_in_its_middle(self):
        """Each folder as it was meant: the short path fits the line, the long one doesn't."""
        self.assertEqual([self.runs[n].get("path_fits") for n in ("short", "long")], ["true", "false"], self.runs)
        self.assertEqual([self.runs[n].get("path_cut") for n in ("short", "long")], ["false", "true"], self.runs)

    def test_the_layout_rules_hold(self):
        for name, m in self.runs.items():
            for tag in ("records_found", "records_restored"):
                for rule in RULES:
                    with self.subTest(folder=name, tag=tag, rule=rule):
                        self.assertEqual(m.get(f"layout_{tag}_{rule}"), "0", m.get("layout_issue"))


if __name__ == "__main__":
    unittest.main()
