"""Add a document lists no folder (round 79, item 111, the owner's decision: "full removal. keeping it is just space
bloat"): the drop area with Choose files…, the reading lines and "Or type it" are the page; nothing on it scans
Downloads or any other folder, and no verb does. A Downloads folder full of health files changes nothing. Every file is
synthetic."""

import os
import tempfile
import unittest

import helpers
import scenarios
import test_seamless
from test_add_redesign import files, stand_in_picker
from test_plan_answered import passed_home

ENGINE = os.path.join(helpers.REPO, "python", "vitruvian")
PAYSLIP = (
    "Earnings statement  Pay date 11/15/2026",
    "Gross pay 3,200.00  Hours 80.00",
    "Federal income tax 412.00",
    "Health insurance (pre-tax) 120.00",
)


def downloads_full_of_health_files():
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    files(folder, [f"HealthAutoExport-2026-10-0{n}-2026-10-30.json" for n in range(1, 8)] + ["lab-report.txt"])
    return folder


class EngineTest(unittest.TestCase):
    def test_no_verb_lists_a_folder_for_add(self):
        out, code = helpers.run(
            helpers.new_home(),
            "recent-docs",
            env={"VITRUVIAN_DOWNLOADS": downloads_full_of_health_files()},
            check=False,
        )
        self.assertNotEqual(code, 0, out)
        self.assertEqual(out.get("error"), "unknown verb")
        self.assertNotIn("recent-docs", out.get("verbs", []))

    def test_readers_gives_choose_files_its_picker(self):
        """Choose files…'s command line comes with the page's reading lines, from the one verb the page runs."""
        picker = stand_in_picker([])
        out, code = helpers.run(helpers.new_home(), "readers", env={"VITRUVIAN_AGENT_BIN": picker})
        self.assertEqual(code, 0, out)
        self.assertEqual(
            out.get("picker"),
            [os.path.join(picker, "omarchy-file-select"), "--title", "Choose files to add", "--multiple"],
        )
        self.assertEqual(
            out.get("no_picker"), "This computer has no file picker. Drop the files on this window instead."
        )
        self.assertEqual(
            out.get("picker_failed"), "The file picker didn't open. Drop the files on this window instead."
        )

    def test_no_module_is_left_for_the_list(self):
        for gone in ("health_files.py", "added_files.py"):
            self.assertFalse(os.path.exists(os.path.join(ENGINE, gone)), gone)
        with open(os.path.join(ENGINE, "views_add.py"), encoding="utf-8") as f:
            text = f.read()
        for name in ("def recent_docs", "def downloads_folder", "Show all files", "Recent in"):
            self.assertNotIn(name, text)

    def test_a_drop_takes_any_document(self):
        """No list sorts files any more: what the person drops or chooses is asked about and sent, a payslip included,
        as a drop always was (D512)."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(folder, "payslip.pdf")
        helpers.write_pdf(path, PAYSLIP)
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add", path)
        self.assertEqual(code, 0, out)

    def test_only_restore_looks_in_downloads(self):
        """Restore from a backup still looks for a backup in Downloads (backup.where_found); nothing else names it."""
        callers = []
        for name in sorted(os.listdir(ENGINE)):
            if not name.endswith(".py") or name == "xdg.py":
                continue
            with open(os.path.join(ENGINE, name), encoding="utf-8") as f:
                if "xdg.downloads(" in f.read():
                    callers.append(name)
        self.assertEqual(callers, ["backup.py"])


PAGE = """
    { wait: "Drop files here", timeout: 30000 },
    { until: rig.settled, quiet: 2 },
    function () {
        rig.say("files", rig.allNamed("add-file").length);
        rig.say("list_title", rig.byName("add-list-title") !== null);
        rig.say("show_all", rig.byName("add-show-all") !== null);
        rig.say("recent", rig.byText("Recent in") !== null);
        rig.say("listed_runs", rig.verbs("recent-docs"));
        rig.say("drop", rig.byName("add-drop") !== null);
        rig.say("choose", rig.byName("add-choose") !== null);
        rig.say("typed", rig.byText("Or type it", true) !== null);
        rig.say("privacy", rig.byName("add-privacy") !== null);
    },
"""


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home, _ = passed_home()
        env = {"VITRUVIAN_AGENT_BIN": stand_in_picker([]), "VITRUVIAN_DOWNLOADS": downloads_full_of_health_files()}
        cls.m = test_seamless.journey(home, "add", PAGE, env=env)

    def test_no_list_and_no_show_all(self):
        self.assertNotIn("miss", self.m)
        got = [self.m.get(k) for k in ("files", "list_title", "show_all", "recent")]
        self.assertEqual(got, ["0", "false", "false", "false"])

    def test_the_page_lists_no_folder(self):
        self.assertEqual(self.m.get("listed_runs"), "0")

    def test_the_rest_of_the_page_stays(self):
        got = [self.m.get(k) for k in ("drop", "choose", "typed", "privacy")]
        self.assertEqual(got, ["true", "true", "true", "true"])


if __name__ == "__main__":
    unittest.main()
