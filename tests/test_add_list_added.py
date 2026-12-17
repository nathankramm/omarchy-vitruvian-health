"""Add a document's list (round 72, the owner's live screenshots, L2): a file Vitruvian already read says "Added Nov 11"
in place of Add, after the health files not added yet, and is still offered under Show all files; an image whose name
gives no hint of health waits behind Show all files. Every file and value is synthetic."""

import hashlib
import json
import os
import unittest

import helpers
import scenarios
from test_health_files import LAB, apple_export, folder, pdf, photo
from test_seamless import HAS_SHELL, NEEDS, journey

LAB2 = ("Lipid panel  Collected 10/02/2026", "LDL-C 98 mg/dL  Reference range 0-99", "HDL-C 55 mg/dL")
RUN = "01JB00000000000000000000AA"
PID = "01JB00000000000000000000PP"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


LIPIDS_ADDED = "2026-10-20T09:00:00-05:00"
STARTED = "2026-10-11T08:00:00-05:00"


def a_document(name, path, recorded=LIPIDS_ADDED, pid=PID):
    """A value a document added: its name and its content's sha256, as the record keeps them."""
    return helpers.entry(
        "ldl_c",
        104,
        recorded[:10],
        "document",
        unit="mg/dL",
        recorded=recorded,
        doc={"sha256": sha(path), "name": name, "typed": False},
        proposal=pid,
        row=1,
        orig={"value": "104", "unit": "mg/dL", "label": "LDL-C"},
    )


def a_run(home, name, started, size=None, state="done", run=RUN):
    """An import run's own line, as the engine writes it: imports/<run id>.json."""
    os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
    log = {"format": 1, "id": run, "source": "apple_health", "name": name, "started": started, "state": state}
    if size is not None:
        log["size"] = size
    with open(os.path.join(home, "imports", f"{run}.json"), "w", encoding="utf-8") as f:
        json.dump(log, f)


def listed(home, downloads):
    out, code = helpers.run(home, "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
    assert code == 0, out
    return out


def rows(out, key):
    return [(d["name"], d.get("added", "")) for d in out[key]]


class AddedTest(unittest.TestCase):
    def setUp(self):
        self.downloads = folder(
            ("new-labs.pdf", pdf(LAB2), 1),
            ("export.zip", apple_export, 20),
            ("lipids.pdf", pdf(LAB), 12),
            ("Lab results.jpg", photo, 40),
        )
        self.home = helpers.new_home()
        lipids = os.path.join(self.downloads, "lipids.pdf")
        steps = helpers.entry("steps", 8000, "2026-10-10", "apple_health", unit="count", recorded=STARTED)
        steps["import"] = RUN
        helpers.write_index(self.home, scenarios.height_only() + [a_document("lipids.pdf", lipids), steps])
        size = os.path.getsize(os.path.join(self.downloads, "export.zip"))
        a_run(self.home, "export.zip", STARTED, size=size)

    def test_an_added_file_says_when_after_the_rest_and_is_offered_again_under_show_all(self):
        out = listed(self.home, self.downloads)
        self.assertEqual(
            rows(out, "docs"),
            [
                ("new-labs.pdf", ""),
                ("Lab results.jpg", ""),
                ("lipids.pdf", "Added Oct 20"),
                ("export.zip", "Added Oct 11"),
            ],
        )
        self.assertEqual(rows(out, "others"), [("lipids.pdf", ""), ("export.zip", "")])

    def test_a_new_export_of_the_same_name_is_not_added(self):
        path = os.path.join(self.downloads, "export.zip")
        with open(path, "ab") as f:
            f.write(b"\0" * 64)
        out = listed(self.home, self.downloads)
        self.assertIn(("export.zip", ""), rows(out, "docs"))

    def test_a_document_of_the_same_name_with_other_content_is_not_added(self):
        pdf(LAB2)(os.path.join(self.downloads, "lipids.pdf"))
        out = listed(self.home, self.downloads)
        self.assertIn(("lipids.pdf", ""), rows(out, "docs"))

    def test_a_removed_document_or_import_is_not_added(self):
        for what in (PID, RUN):
            out, code = helpers.run(self.home, "undo", what)
            self.assertEqual(code, 0, out)
        out = listed(self.home, self.downloads)
        self.assertEqual([a for _, a in rows(out, "docs")], ["", "", "", ""])

    def test_a_failed_import_is_not_added(self):
        a_run(self.home, "export.zip", "2026-10-11T08:00:00-05:00", size=1, state="failed")
        size = os.path.getsize(os.path.join(self.downloads, "export.zip"))
        a_run(self.home, "export.zip", "2026-10-12T08:00:00-05:00", size=size, state="failed")
        out = listed(self.home, self.downloads)
        self.assertIn(("export.zip", ""), rows(out, "docs"))


class BeforeSizesTest(unittest.TestCase):
    """An import run from before round 72 kept no size: the zip of its name, unchanged since the run started."""

    def test_unchanged_since_the_run_is_added_and_changed_since_is_not(self):
        downloads = folder(("export.zip", apple_export, 20), ("health.zip", apple_export, 2))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        a_run(home, "export.zip", "2026-10-11T08:00:00-05:00", run="01JB00000000000000000000A1")
        a_run(home, "health.zip", "2026-10-11T08:00:00-05:00", run="01JB00000000000000000000A2")
        out = listed(home, downloads)
        self.assertEqual(rows(out, "docs"), [("health.zip", ""), ("export.zip", "Added Oct 11")])


class TheImportKeepsItsSizeTest(unittest.TestCase):
    def test_a_run_keeps_its_zip_s_size(self):
        downloads = folder(("export.zip", apple_export, 1))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(downloads, "export.zip")
        out, code = helpers.run(home, "import-apple-health", path)
        self.assertEqual(code, 0, out)
        logs = [n for n in os.listdir(os.path.join(home, "imports")) if n.endswith(".json")]
        with open(os.path.join(home, "imports", logs[0]), encoding="utf-8") as f:
            self.assertEqual(json.load(f).get("size"), os.path.getsize(path))
        self.assertEqual(rows(listed(home, downloads), "docs")[0][1][: len("Added ")], "Added ")


class PicturesTest(unittest.TestCase):
    """A photo of a paper lab report is a health file, so a name says which pictures are: any image whose name gives
    no hint waits behind Show all files, however new."""

    def test_a_named_picture_is_listed_and_an_ordinary_one_waits(self):
        names = ("IMG_1234.jpg", "Screenshot 2026-10-29.png", "LabResults.png", "blood_panel.jpeg", "HbA1c.webp")
        downloads = folder(*((n, photo, 1) for n in names))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out = listed(home, downloads)
        self.assertEqual(
            ([n for n, _ in rows(out, "docs")], [n for n, _ in rows(out, "others")]),
            (["LabResults.png", "blood_panel.jpeg", "HbA1c.webp"], ["IMG_1234.jpg", "Screenshot 2026-10-29.png"]),
        )

    def test_export_is_no_hint_in_a_picture_s_name(self):
        """Exports are zips (round 74, the owner's live screenshots): a picture named for one waits behind Show all
        files unless another word says health, and an export's zip is listed as before."""
        downloads = folder(
            ("records-export.png", photo, 1),
            ("Exports.jpeg", photo, 2),
            ("lab-export.png", photo, 3),
            ("export.zip", apple_export, 4),
        )
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out = listed(home, downloads)
        self.assertEqual(
            ([n for n, _ in rows(out, "docs")], [n for n, _ in rows(out, "others")]),
            (["lab-export.png", "export.zip"], ["records-export.png", "Exports.jpeg"]),
        )

    def test_a_word_inside_another_is_no_hint(self):
        downloads = folder(("labrador.jpg", photo, 1), ("lab.jpg", photo, 2), ("scan_0001.png", photo, 3))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out = listed(home, downloads)
        self.assertEqual([n for n, _ in rows(out, "docs")], ["lab.jpg", "scan_0001.png"])


SHOWN = """
        { wait: "Added Oct 20" },
        function () {
            var seen = [];
            rig.allNamed("add-file").forEach(function (r) {
                var row = [];
                rig.each(r, function (it) {
                    // a button and its label both say "Add": the row's words, each once
                    var shown = it.visible && it.text !== undefined && it.text !== "" && it.width > 0;
                    if (shown && row[row.length - 1] !== it.text) row.push(it.text);
                });
                seen.push(row.join("/"));
            });
            rig.say("rows", seen.join("|"));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheWindowTest(unittest.TestCase):
    def test_an_added_file_shows_its_day_after_its_date_and_no_add(self):
        downloads = folder(("new-labs.pdf", pdf(LAB2), 1), ("lipids.pdf", pdf(LAB), 12))
        home = helpers.new_home()
        lipids = os.path.join(downloads, "lipids.pdf")
        helpers.write_index(home, scenarios.height_only() + [a_document("lipids.pdf", lipids)])
        m = journey(home, "add", SHOWN, env={"VITRUVIAN_DOWNLOADS": downloads})
        first, second = m["rows"].split("|")[:2]
        self.assertTrue(first.startswith("Add/new-labs.pdf"), m["rows"])
        self.assertRegex(second, r"^lipids\.pdf/[^/]+/Added Oct 20$")

    def test_with_nothing_added_the_name_follows_the_add_button(self):
        """The first column is no wider than Add: the 72-shots pictures showed a gap of 12 px after every Add."""
        downloads = folder(("new-labs.pdf", pdf(LAB2), 1), ("lipids.pdf", pdf(LAB), 12))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        m = journey(home, "add", GAP, env={"VITRUVIAN_DOWNLOADS": downloads})
        gaps = [float(g) for g in m["gaps"].split(",")]
        self.assertEqual(len(gaps), 2, m)
        for gap in gaps:
            self.assertLess(abs(gap), 1.0, m)


# each row: how much wider its first column is than its Add button
GAP = """
        { wait: "new-labs.pdf" },
        function () {
            var gaps = [];
            rig.allNamed("add-file").forEach(function (r) {
                var first = r.children[0];
                var add = null;
                rig.each(first, function (it) { if (!add && it.compact === true && it.text === "Add") add = it; });
                gaps.push(add ? (first.width - add.width).toFixed(1) : "none");
            });
            rig.say("gaps", gaps.join(","));
        },
"""

# where each file's name starts, and whether what it says of its day overlaps its date or leaves the view
NAMES = """
        { wait: "new-labs.pdf" }, 300,
        function () {
            var names = ["new-labs.pdf", "lipids.pdf", "blood-panel-from-the-clinic.png"];
            var left = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0).x; };
            var xs = [], added = [];
            rig.allNamed("add-file").forEach(function (r) {
                var name = null, date = null, day = null;
                rig.each(r, function (it) {
                    if (!it.visible || typeof it.text !== "string") return;
                    if (names.indexOf(it.text) >= 0) name = it;
                    else if (it.text.indexOf("Added ") === 0) day = it;
                    else if (/^[A-Z][a-z][a-z] \\d/.test(rig.plain(it.text))) date = it;
                });
                if (name === null) return;
                xs.push(name.text + "=" + left(name).toFixed(1));
                if (day === null) return;
                var clear = day !== null && date !== null && left(day) > left(date) + date.implicitWidth;
                added.push(clear && left(day) + day.width <= rig.win.width - 1 ? "clear" : "covered");
            });
            rig.say("names", xs.join(","));
            rig.say("added", added.join(","));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NamesLineUpTest(unittest.TestCase):
    """Round 74, the owner's live screenshots: one row saying "Added Dec 14" pushed every name right, away from its Add.
    A name starts at one place on every row, whether or not any file was added."""

    def test_names_start_at_one_place_with_and_without_an_added_file(self):
        picture = "blood-panel-from-the-clinic.png"
        downloads = folder(("new-labs.pdf", pdf(LAB2), 1), ("lipids.pdf", pdf(LAB), 12), (picture, photo, 5))
        lipids = os.path.join(downloads, "lipids.pdf")
        records = {}
        for name, rows_ in (("none", []), ("one", [a_document("lipids.pdf", lipids)])):
            records[name] = helpers.new_home()
            helpers.write_index(records[name], scenarios.height_only() + rows_)
        for width in (1100, 760):
            for theme in ("dark", "light"):
                with self.subTest(width=width, theme=theme):
                    env = {"VITRUVIAN_DOWNLOADS": downloads, "THEME": theme}
                    got = {k: journey(home, "add", NAMES, width=width, env=env) for k, home in records.items()}
                    starts = {k: dict(pair.rsplit("=", 1) for pair in m["names"].split(",")) for k, m in got.items()}
                    self.assertEqual(
                        sorted(starts["one"]), ["blood-panel-from-the-clinic.png", "lipids.pdf", "new-labs.pdf"]
                    )
                    self.assertEqual(len(set(starts["one"].values())), 1, starts)
                    self.assertEqual(starts["one"], starts["none"])
                    self.assertEqual((got["none"]["added"], got["one"]["added"]), ("", "clear"))


if __name__ == "__main__":
    unittest.main()
