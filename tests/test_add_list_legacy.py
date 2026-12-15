"""Add a document's list on a record an earlier version made (round 73, the owner's live screenshots, item 71): a file
says "Added Nov 11" only when what the record holds proves Vitruvian read it, never by its name alone. Every shape here
is one an earlier version wrote, seen by running it (v0.1.0, v0.1.9, v0.1.17, and the last version before WHOOP's own
files were refused); every file and value is synthetic."""

import datetime as dt
import hashlib
import json
import os
import shutil
import unittest
import zipfile

import helpers
import scenarios
import test_any_zip as az
import test_apple_health as ah
import test_whoop as tw
from test_health_files import DAY, LAB, NOON, apple_export, folder, pdf
from vitruvian import store, views_add

LAB2 = ("Lipid panel  Collected 10/02/2026", "LDL-C 98 mg/dL  Reference range 0-99", "HDL-C 55 mg/dL")
WHOOP = "my_whoop_data_2026_10_09.zip"
PID = "01JB00000000000000000000PP"
STARTED = "2026-10-11T08:00:00-05:00"
READ = "2026-10-20T09:00:00-05:00"
LATER = "2026-10-24T09:00:00-05:00"


def sha_of(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with open(path, "rb") as f:
        return sha_of(f.read())


def together(shas):
    """The one sha256 the record keeps for files dropped together: of their own, in the order dropped."""
    return sha_of("".join(shas).encode())


def a_doc(name, sha, recorded=READ, pid=PID, metric="ldl_c", value=104, unit="mg/dL"):
    """A value a document added, as every version since v0.1.0 keeps it: the document's name and sha256."""
    return helpers.entry(
        metric,
        value,
        recorded[:10],
        "document",
        unit=unit,
        recorded=recorded,
        doc={"sha256": sha, "name": name, "typed": False},
        proposal=pid,
        row=1,
        orig={"value": str(value), "unit": unit, "label": metric},
    )


def an_old_run(home, run, name, source, started=STARTED):
    """An import run's line as v0.1.0 to v0.1.17 wrote it: every field the same in each, and no size."""
    os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
    log = {
        "added": 3,
        "finished": started,
        "format": 1,
        "held": 0,
        "id": run,
        "name": name,
        "skipped": 0,
        "source": source,
        "started": started,
        "state": "done",
        "unchanged": 0,
        "updated": 0,
    }
    with open(os.path.join(home, "imports", f"{run}.json"), "w", encoding="utf-8") as f:
        json.dump(log, f)


def whoop_export(path):
    shutil.copyfile(tw.write(tw.month()), path)


def health_connect(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("health_connect_export.db", b"SQLite format 3\x00 a synthetic database")


def members(path):
    """{file name: its sha256} for every file in the zip."""
    with zipfile.ZipFile(path) as z:
        return {os.path.basename(n): sha_of(z.read(n)) for n in z.namelist() if not n.endswith("/")}


def record(*entries):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + list(entries))
    return home


def added(home, downloads):
    out, code = helpers.run(home, "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
    assert code == 0, out
    return {d["name"]: d.get("added", "") for d in out["docs"]}


class OldImportRunsTest(unittest.TestCase):
    """v0.1.0 to v0.1.17 kept an import's zip by its name and when its run started: the zip of that name, unchanged
    since, is the one it read."""

    def setUp(self):
        self.downloads = folder(
            ("export.zip", apple_export, 20), ("Health Connect.zip", health_connect, 21), (WHOOP, whoop_export, 22)
        )
        self.home = record()
        for at, (name, source) in enumerate(
            (("export.zip", "apple_health"), ("Health Connect.zip", "health_connect"), (WHOOP, "whoop"))
        ):
            an_old_run(self.home, f"01JB0000000000000000000R{at:02d}", name, source)

    def test_each_export_unchanged_since_its_run_is_added(self):
        self.assertEqual(
            added(self.home, self.downloads),
            {"export.zip": "Added Oct 11", "Health Connect.zip": "Added Oct 11", WHOOP: "Added Oct 11"},
        )

    def test_one_changed_since_is_not(self):
        """Downloaded again, or copied: nothing the record holds says it is the zip the run read."""
        path = os.path.join(self.downloads, "export.zip")
        later = os.path.getmtime(path) + 3 * DAY
        os.utime(path, (later, later))
        self.assertEqual(added(self.home, self.downloads)["export.zip"], "")


class WhoopFilesReadTest(unittest.TestCase):
    """Before Vitruvian refused WHOOP's own files, an agent read them as documents named for the files inside the
    zip: the zip is added when each file its import reads is one of them, by content."""

    def setUp(self):
        self.downloads = folder((WHOOP, whoop_export, 22))
        self.inside = members(os.path.join(self.downloads, WHOOP))

    def doc(self, name, recorded=READ, pid=PID, sha=None):
        return a_doc(name, sha or self.inside[name], recorded, pid, "resting_hr", 56, "bpm")

    def shown(self, *entries):
        return added(record(*entries), self.downloads)[WHOOP]

    def test_each_read_alone_is_added_on_the_last_day(self):
        cycles = self.doc("physiological_cycles.csv", READ, "01JB000000000000000000PP01")
        sleeps = self.doc("sleeps.csv", LATER, "01JB000000000000000000PP02")
        self.assertEqual(self.shown(cycles, sleeps), "Added Oct 24")

    def test_one_of_them_read_is_not(self):
        self.assertEqual(self.shown(self.doc("sleeps.csv")), "")

    def test_another_export_s_file_of_that_name_is_not(self):
        other = sha_of(b"Cycle start time,Cycle end time,Cycle timezone\n2026-09-01 07:00:00,,UTC-05:00\n")
        self.assertEqual(self.shown(self.doc("physiological_cycles.csv", sha=other), self.doc("sleeps.csv")), "")

    def test_dropped_together_is_added(self):
        names = ("physiological_cycles.csv", "sleeps.csv", "journal_entries.csv", "workouts.csv")
        names = tuple(n for n in names if n in self.inside)
        doc = a_doc("_ ".join(names), together([self.inside[n] for n in names]))
        self.assertEqual(self.shown(doc), "Added Oct 20")

    def test_dropped_together_without_the_sleeps_is_not(self):
        names = [n for n in self.inside if n != "sleeps.csv"]
        doc = a_doc("_ ".join(names), together([self.inside[n] for n in names]))
        self.assertEqual(self.shown(doc), "")

    def test_dropped_together_in_another_order_is_not(self):
        names = ["sleeps.csv", "physiological_cycles.csv"]
        doc = a_doc("physiological_cycles.csv_ sleeps.csv", together([self.inside[n] for n in names]))
        self.assertEqual(self.shown(doc), "")

    def test_removed_is_not(self):
        home = record(self.doc("physiological_cycles.csv"), self.doc("sleeps.csv"))
        out, code = helpers.run(home, "undo", PID)
        self.assertEqual(code, 0, out)
        self.assertEqual(added(home, self.downloads)[WHOOP], "")


class DroppedTogetherTest(unittest.TestCase):
    """Several documents dropped together are kept as one: their names joined, one sha256 of their contents in
    order. Each is added while all of them are still beside it, unchanged."""

    def setUp(self):
        self.downloads = folder(("lipids.pdf", pdf(LAB), 12), ("panel.pdf", pdf(LAB2), 13))
        self.paths = [os.path.join(self.downloads, n) for n in ("lipids.pdf", "panel.pdf")]
        self.home = record(a_doc("lipids.pdf_ panel.pdf", together([file_sha(p) for p in self.paths])))

    def test_both_are_added(self):
        self.assertEqual(added(self.home, self.downloads), {"lipids.pdf": "Added Oct 20", "panel.pdf": "Added Oct 20"})

    def test_one_changed_and_neither_is(self):
        pdf(LAB2)(self.paths[0])
        self.assertEqual(added(self.home, self.downloads), {"lipids.pdf": "", "panel.pdf": ""})

    def test_one_gone_and_the_other_is_not(self):
        os.remove(self.paths[1])
        self.assertEqual(added(self.home, self.downloads), {"lipids.pdf": ""})


class ContentTest(unittest.TestCase):
    def test_the_same_content_under_another_name_is_added(self):
        """A document downloaded again is saved as "lipids (1).pdf": its content says Vitruvian read it."""
        downloads = folder(("lipids (1).pdf", pdf(LAB), 12))
        home = record(a_doc("lipids.pdf", file_sha(os.path.join(downloads, "lipids (1).pdf"))))
        self.assertEqual(added(home, downloads), {"lipids (1).pdf": "Added Oct 20"})

    def test_the_day_is_its_own_content_s(self):
        """Round 72 took the last day of any document of the name: the other lipids.pdf, read later."""
        downloads = folder(("lipids.pdf", pdf(LAB), 12))
        mine = file_sha(os.path.join(downloads, "lipids.pdf"))
        other = sha_of(b"%PDF-1.4 another lipid panel")
        home = record(a_doc("lipids.pdf", mine), a_doc("lipids.pdf", other, LATER, "01JB000000000000000000PP09"))
        self.assertEqual(added(home, downloads), {"lipids.pdf": "Added Oct 20"})


class FoundInsideTest(unittest.TestCase):
    """An export found inside another zip is imported from a scratch copy: its run keeps the zip it was found in, by
    name and size. Such a zip waits behind Show all files, which offers Add again (round 72), so the day is kept for
    what reads the record next."""

    def setUp(self):
        apple = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        self.outer = az.nested("phone health.zip", "export.zip", apple)
        os.utime(self.outer, (NOON - DAY, NOON - DAY))
        self.home = record()
        out, code = helpers.run(self.home, "add", self.outer)
        self.assertEqual((code, out.get("kind")), (0, "import"), out)
        given = json.loads(out["environment"]["VITRUVIAN_ARGS"])
        done, code = helpers.run(self.home, "import-apple-health", *given)
        self.assertEqual(code, 0, done)

    def day(self):
        return views_add._added(store.Store(self.home), dt.date(2026, 10, 30))(self.outer)

    def test_its_run_keeps_the_zip_it_was_found_in(self):
        (log,) = [n for n in os.listdir(os.path.join(self.home, "imports")) if n.endswith(".json")]
        with open(os.path.join(self.home, "imports", log), encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual(kept.get("within"), {"name": "phone health.zip", "size": os.path.getsize(self.outer)})
        self.assertEqual(self.day(), dt.date(2026, 10, 30))

    def test_that_zip_changed_since_is_not_read(self):
        with open(self.outer, "ab") as f:
            f.write(b"\0" * 64)
        self.assertIsNone(self.day())


if __name__ == "__main__":
    unittest.main()
