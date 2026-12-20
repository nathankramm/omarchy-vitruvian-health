"""Add a document, redesigned (round 78, item 106): a drop area lit while a file is dragged over it, with Choose files…
in it, Omarchy's own file picker (omarchy-file-select; under a test only a stand-in, never a real one); one question
listing every file and where it goes, Add or Cancel, nothing before Add; ten files at a time; the five newest health
files in Downloads, named by XDG, and no list at all where there is none."""

import json
import os
import stat
import sys
import tempfile
import unittest

import helpers
import test_seamless
from test_plan_answered import passed_home
from test_reader_named import tree

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

PICKER = "omarchy-file-select"
NONE = "This computer has no file picker. Drop the files on this window instead."
FAILED = "The file picker didn't open. Drop the files on this window instead."


def scratch():
    return tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])


def files(folder, names):
    """Made-up files: a lab note, Health Auto Export's JSON in its own shape, anything else as plain words."""
    paths = []
    for name in names:
        path = os.path.join(folder, name)
        if name.endswith(".json"):
            hf.summary_month(hf.dt.date(2026, 10, 30)).write(path)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write("LDL 104 mg/dL\n")
        paths.append(path)
    return paths


def stand_in_picker(prints, code=0):
    """A folder holding the picker's stand-in: it notes what it was asked, prints `prints`, and exits `code`."""
    folder = scratch()
    path = os.path.join(folder, PICKER)
    lines = "".join(f"printf '%s\\n' '{p}'\n" for p in prints)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "$0.asked"\n{lines}exit {code}\n')
    os.chmod(path, stat.S_IRWXU)
    return folder


def asked_of(folder):
    """What the stand-in was asked; [] where it never ran."""
    path = os.path.join(folder, PICKER + ".asked")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


class SeveralFilesTest(unittest.TestCase):
    """One question lists every file and where it goes; nothing is read, copied or sent before Add."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.run(self.home, "card")
        self.folder = scratch()

    def ask(self, *paths):
        before = tree(self.home)
        out, code = helpers.run(self.home, "add-ask", *paths)
        self.assertEqual(tree(self.home), before, "add-ask wrote to the record")
        self.assertFalse(os.path.exists(os.path.join(self.home, "request.json")))
        return out, code

    def test_each_file_and_where_it_goes(self):
        lab, export, odd = files(self.folder, ["lab.txt", "HealthAutoExport-2026-10-01-2026-10-30.json", "notes.docx"])
        out, code = self.ask(lab, export, odd)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["title"], "Add 2 of 3 files?")
        self.assertEqual(out["button"], "Add")
        self.assertEqual(
            out["files"],
            [
                {"name": "lab.txt", "goes": "goes to your agent (Claude)"},
                {"name": "HealthAutoExport-2026-10-01-2026-10-30.json", "goes": "read on this computer"},
                {"name": "notes.docx", "goes": "not added: Vitruvian can't read that file type"},
            ],
        )
        # the answer adds only what goes somewhere, the export first, as add-many takes it
        self.assertEqual(out["paths"], [export, lab])
        self.assertEqual(
            out["details"],
            "Claude reads all of each document, including your name and anything else on it. Claude sends them to "
            "Anthropic, unless you set Claude up with another provider.",
        )

    def test_exports_alone_stay_on_this_computer(self):
        one, two = files(
            self.folder, ["HealthAutoExport-2026-10-01-2026-10-30.json", "HealthAutoExport-2026-09-01-2026-09-30.json"]
        )
        out, code = self.ask(one, two)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["title"], "Add 1 of 2 files?")
        self.assertEqual(out["files"][0]["goes"], "read on this computer")
        self.assertEqual(out["files"][1]["goes"], "not added: one import at a time: add it when this one finishes")
        self.assertEqual(out["details"], "Vitruvian reads an export itself: it never goes to your agent.")
        self.assertEqual(out["paths"], [one])

    def test_ten_at_a_time(self):
        paths = files(self.folder, [f"lab-{n:02d}.txt" for n in range(11)])
        out, code = self.ask(*paths)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["title"], "Add 10 of 11 files?")
        self.assertEqual(
            out["files"][-1], {"name": "lab-10.txt", "goes": "not added: ten files at a time: add it after these"}
        )
        self.assertEqual(out["paths"], paths[:10])

    def test_none_that_can_be_added_asks_nothing(self):
        paths = files(self.folder, ["a.docx", "b.docx"])
        out, code = self.ask(*paths)
        self.assertEqual(code, 1, out)
        self.assertNotIn("files", out)
        self.assertTrue(out["error"].startswith("Not added: a.docx (Vitruvian can't read that file type)"), out)

    def test_add_many_takes_ten_too(self):
        paths = files(self.folder, [f"lab-{n:02d}.txt" for n in range(11)])
        out, _ = helpers.run(self.home, "add-many", *paths)
        self.assertIn(
            "lab-10.txt (ten files at a time: add it after these)", out.get("text", "") + out.get("error", "")
        )


class PickerTest(unittest.TestCase):
    """Choose files… runs Omarchy's picker; under a test only the stand-in, and none where none is there."""

    def recent(self, env):
        out, code = helpers.run(helpers.new_home(), "recent-docs", env=env)
        self.assertEqual(code, 0, out)
        return out

    def test_the_stand_in_by_its_path_several_files_and_adds_title(self):
        folder = stand_in_picker([])
        out = self.recent({"VITRUVIAN_AGENT_BIN": folder})
        self.assertEqual(
            out.get("picker"), [os.path.join(folder, PICKER), "--title", "Choose files to add", "--multiple"]
        )
        self.assertEqual((out.get("no_picker"), out.get("picker_failed")), (NONE, FAILED))

    def test_none_without_a_stand_in(self):
        self.assertEqual(self.recent({"VITRUVIAN_AGENT_BIN": scratch()}).get("picker"), [])
        # a test never looks a real picker up: no stand-in folder named, no picker
        env = {"VITRUVIAN_AGENT_BIN": ""}
        self.assertEqual(self.recent(env).get("picker"), [])


class RecentTest(unittest.TestCase):
    """The five newest health files in Downloads, under "Recent in"; nothing listed where there is none."""

    def recent(self, downloads):
        out, code = helpers.run(helpers.new_home(), "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
        self.assertEqual(code, 0, out)
        return out

    def test_five_at_most(self):
        folder = scratch()
        files(folder, [f"HealthAutoExport-2026-10-0{n}-2026-10-30.json" for n in range(1, 8)])
        out = self.recent(folder)
        self.assertEqual(len(out["docs"]), 5)
        self.assertTrue(out["title"].startswith("Recent in "), out["title"])

    def test_no_health_file_lists_nothing(self):
        folder = scratch()
        files(folder, ["notes.docx", "budget.txt"])
        out = self.recent(folder)
        self.assertEqual((out["docs"], out["others"]), ([], []))

    def test_a_folder_that_isnt_there_lists_nothing(self):
        out = self.recent(os.path.join(scratch(), "gone"))
        self.assertEqual((out["docs"], out["others"]), ([], []))

    def test_xdg_download_dir_names_the_folder(self):
        from vitruvian import xdg

        home = scratch()
        theirs = os.path.join(home, "Fichiers")
        self.assertEqual(xdg.user_dir({"HOME": home, "XDG_DOWNLOAD_DIR": theirs}, "DOWNLOAD"), theirs)
        # "$HOME/…", as user-dirs.dirs writes it
        said = {"HOME": home, "XDG_DOWNLOAD_DIR": "$HOME/Fichiers"}
        self.assertEqual(xdg.user_dir(said, "DOWNLOAD"), theirs)
        # $HOME alone names no folder: the file's, else the usual one
        self.assertEqual(
            xdg.user_dir({"HOME": home, "XDG_DOWNLOAD_DIR": "$HOME"}, "DOWNLOAD"), os.path.join(home, "Downloads")
        )


# the page, top to bottom: the drop area with its button inside, lit while a file is dragged over it; the picker's
# files asked about in one question; Cancel; and the list
PAGE = """
    { wait: "Drop files here", timeout: 30000 },
    function () {
        var zone = rig.byName("add-drop"), choose = rig.byName("add-choose");
        var z = zone.mapToItem(rig.win.contentItem, 0, 0), c = choose.mapToItem(rig.win.contentItem, 0, 0);
        rig.say("inside", c.x >= z.x && c.y >= z.y && c.x + choose.width <= z.x + zone.width
            && c.y + choose.height <= z.y + zone.height);
        rig.say("lit_before", zone.lit);
        rig.say("activity_start", JSON.stringify(panel.card.activity.text));
        rig.say("works", rig.byName("add-works").text);
        var drag = Qt.createQmlObject('import QtQuick; Item { width: 4; height: 4; Drag.keys: ["text/uri-list"] }',
            rig.win.contentItem);
        var mid = zone.mapToItem(rig.win.contentItem, zone.width / 2, zone.height / 2);
        drag.x = mid.x; drag.y = mid.y;
        drag.Drag.active = true;
        rig.say("lit_dragging", zone.lit);
        drag.Drag.cancel();
        drag.Drag.active = false;
        drag.destroy();
        rig.say("lit_after", zone.lit);
        rig.say("listed", rig.allNamed("add-file").length);
        rig.say("list_title", rig.byName("add-list-title") !== null);
        rig.clickItem(choose);
    },
    { wait: "Add 2 of 3 files?", timeout: 30000 },
    { ms: 1500 },
    function () {
        var names = rig.allNamed("prompt-row-name").map(function (t) { return t.text; });
        var goes = rig.allNamed("prompt-row-goes").map(function (t) { return t.text; });
        rig.say("rows", JSON.stringify(names.map(function (n, i) { return n + ": " + goes[i]; })));
        rig.say("go", rig.byName("drop-ask-go").text);
        var activity = JSON.stringify(panel.card.activity.text);
        rig.say("before_add", panel.view + " " + activity + " " + (panel.result === null));
        rig.clickItem(rig.byName("drop-ask-cancel"));
    },
    { gone: "Add 2 of 3 files?", timeout: 30000 },
    function () {
        rig.say("after_cancel", panel.view + " " + (panel.dropAsk === null) + " " + (panel.result === null));
    },
"""

NO_PICKER = """
    { wait: "Drop files here", timeout: 30000 },
    function () { rig.clickItem(rig.byName("add-choose")); },
    { wait: "This computer has no file picker.", timeout: 30000 },
    function () { rig.say("said", rig.byText("This computer has no file picker.") !== null); },
"""


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home, _ = passed_home()
        picked = scratch()
        cls.paths = files(picked, ["lab.txt", "HealthAutoExport-2026-10-01-2026-10-30.json", "notes.docx"])
        cls.picker = stand_in_picker(cls.paths)
        downloads = scratch()
        files(downloads, [f"HealthAutoExport-2026-10-0{n}-2026-10-30.json" for n in range(1, 8)])
        env = {"VITRUVIAN_AGENT_BIN": cls.picker, "VITRUVIAN_DOWNLOADS": downloads}
        cls.m = test_seamless.journey(home, "add", PAGE, env=env)
        empty = scratch()
        cls.none = test_seamless.journey(
            home, "add", NO_PICKER, env={"VITRUVIAN_AGENT_BIN": empty, "VITRUVIAN_DOWNLOADS": empty}
        )

    def test_the_button_is_inside_the_drop_area(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual(self.m.get("inside"), "true", self.m)

    def test_it_lights_while_a_file_is_dragged_over_it(self):
        self.assertEqual(
            [self.m.get(k) for k in ("lit_before", "lit_dragging", "lit_after")], ["false", "true", "false"]
        )

    def test_the_line_under_it_names_what_works(self):
        self.assertIn("lab report, visit note, scan or photo of paper", self.m.get("works", ""))
        self.assertIn("Apple Health, Health Auto Export, Health Connect and WHOOP exports", self.m.get("works", ""))

    def test_the_picker_asked_for_several_files_under_adds_title(self):
        self.assertEqual(asked_of(self.picker), ["--title", "Choose files to add", "--multiple"])

    def test_one_question_lists_each_file_and_where_it_goes(self):
        self.assertEqual(
            json.loads(self.m.get("rows", "[]")),
            [
                "lab.txt: goes to your agent (Claude)",
                "HealthAutoExport-2026-10-01-2026-10-30.json: read on this computer",
                "notes.docx: not added: Vitruvian can't read that file type",
            ],
        )
        self.assertEqual(self.m.get("go"), "Add")

    def test_nothing_happens_before_add(self):
        """The window stays on Add, its activity line as it was (the sample's own plan result), and nothing reported."""
        self.assertEqual(self.m.get("before_add"), f"add {self.m.get('activity_start')} true")
        self.assertEqual(self.m.get("after_cancel"), "add true true")
        self.assertEqual(self.m["opened"], [])

    def test_five_recent_health_files(self):
        self.assertEqual((self.m.get("listed"), self.m.get("list_title")), ("5", "true"))

    def test_no_picker_says_so(self):
        self.assertNotIn("miss", self.none)
        self.assertEqual(self.none.get("said"), "true")


if __name__ == "__main__":
    unittest.main()
