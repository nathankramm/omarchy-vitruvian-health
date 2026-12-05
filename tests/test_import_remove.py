"""An import can leave the record (round 26, item 0; supersedes D167's "No Undo for imports"): each run has Remove and
Restore, the flow documents have (D173), and Records lists every run under one line per source."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
import test_apple_health as ah
from vitruvian import store
from vitruvian.record import Record

HR = ah.HK + "RestingHeartRate"


def hr(day, bpm):
    return ah.rec(HR, str(bpm), f"2026-10-{day:02d} 07:00:00 -0500", unit="count/min")


def card(home):
    out, _ = helpers.run(home, "card")
    return out


def resting(home):
    """Health's 30-day average and the brief's, for resting heart rate."""
    row = next(r for r in card(home)["health"]["daily"] if r["id"] == "resting_hr")
    helpers.run(home, "plan-brief")
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        brief = json.load(f)
    daily = next(r for r in brief["daily_ideals"] if r["id"] == "resting_hr")
    return row["mean30"], daily["mean_30_days"]


def imports_group(home):
    return next((g for g in card(home)["records"]["groups"] if g["id"] == "imports"), None)


def runs(home, source=0):
    return imports_group(home)["sources"][source]["runs"]


class RemoveAnImportTest(unittest.TestCase):
    """Import A, then B that supersedes some of A's values: remove B and A's values are current again; restore B and
    they are superseded again; Health and the brief follow each step."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        a = ah.make_zip([hr(20, 60), hr(21, 60), hr(22, 60)])
        b = ah.make_zip([hr(21, 68), hr(22, 68), hr(23, 68)])
        self.assertEqual(helpers.run(self.home, "import-apple-health", a)[1], 0)
        self.a = runs(self.home)[0]
        self.assertEqual(helpers.run(self.home, "import-apple-health", b)[1], 0)
        self.b = runs(self.home)[0]

    def test_each_run_is_listed_newest_first_with_remove(self):
        lines = runs(self.home)
        self.assertEqual([ln["proposal"] for ln in lines], [self.b["proposal"], self.a["proposal"]])
        self.assertNotEqual(self.a["proposal"], self.b["proposal"])
        # B's three values count; A's 21st and 22nd were replaced by B, so one of A's still counts
        self.assertEqual([ln["what"] for ln in lines], ["3 values", "1 value"])
        self.assertEqual([ln["name"] for ln in lines], ["export.zip", "export.zip"])
        self.assertTrue(all(ln["remove"] for ln in lines))
        self.assertEqual(lines[0]["remove_ask"], "Remove 3 values?")

    def test_remove_b_brings_a_back_and_restore_takes_it_away_again(self):
        self.assertEqual(resting(self.home), ("66 bpm", "66 bpm"))
        out, code = helpers.run(self.home, "undo", self.b["proposal"])
        self.assertEqual((code, out.get("undone")), (0, 3), out)
        # A's three 60s are current again: the 21st and 22nd that B had replaced, and the 20th
        self.assertEqual(resting(self.home), ("60 bpm", "60 bpm"))
        removed = runs(self.home)[0]
        self.assertTrue(removed["removed"])
        self.assertFalse(removed["remove"])
        out, code = helpers.run(self.home, "restore", self.b["proposal"])
        self.assertEqual((code, out.get("restored")), (0, 3), out)
        self.assertEqual(resting(self.home), ("66 bpm", "66 bpm"))
        self.assertFalse(runs(self.home)[0]["removed"])

    def test_the_record_stays_append_only(self):
        before, _ = store.Store(self.home).read_index()
        helpers.run(self.home, "undo", self.b["proposal"])
        after, _ = store.Store(self.home).read_index()
        self.assertEqual(after[: len(before)], before)
        self.assertTrue(all(e.get("void") and e.get("undo") == self.b["proposal"] for e in after[len(before) :]))

    def test_a_new_import_after_a_remove_still_reads_its_keys(self):
        helpers.run(self.home, "undo", self.b["proposal"])
        again = ah.make_zip([hr(21, 68), hr(22, 68), hr(23, 68)])
        out, _ = helpers.run(self.home, "import-apple-health", again)
        # B's values are new again: A's stand for the 21st and 22nd, which they replace
        self.assertEqual((out["added"], out["updated"]), (1, 2), out)
        self.assertEqual(resting(self.home), ("66 bpm", "66 bpm"))


class RunListTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def test_a_run_that_added_nothing_is_listed_too(self):
        z = ah.make_zip([hr(20, 60)])
        helpers.run(self.home, "import-apple-health", z)
        helpers.run(self.home, "import-apple-health", z)
        lines = runs(self.home)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["what"], "Nothing new")
        self.assertFalse(lines[0]["remove"])

    def test_one_line_per_source_names_its_last_import(self):
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(20, 60)]))
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(21, 61)]))
        group = imports_group(self.home)
        self.assertEqual(group["title"], "Imports")
        (source,) = group["sources"]
        self.assertEqual(source["text"], "Apple Health · last import Oct 30")
        self.assertEqual(source["show_all"], "Show all (2) ›")

    def test_a_removed_import_is_counted_and_said(self):
        """Round 40, G-4: every run removed, the source still read "last import Oct 30" over "Show all (0) ›", and the
        Restore a day after the Remove sat behind it."""
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(20, 60)]))
        run_id = runs(self.home)[0]["proposal"]
        out, code = helpers.run(self.home, "undo", run_id)
        self.assertEqual(code, 0, out)
        (source,) = imports_group(self.home)["sources"]
        self.assertEqual(source["text"], "Apple Health · last import Oct 30 · removed")
        self.assertEqual(source["show_all"], "Show all (1) ›")
        self.assertTrue(source["runs"][0]["restorable"])

    def test_an_import_from_before_run_ids_is_removable_too(self):
        """The owner's first imports were made before runs had ids: one `recorded` time is one run."""
        old = [
            helpers.entry(
                "resting_hr",
                58,
                scenarios.d(3),
                "apple_health",
                unit="bpm",
                recorded="2026-10-27T07:00:00-05:00",
                key="resting_hr|2026-10-27|",
            ),
            helpers.entry(
                "resting_hr",
                59,
                scenarios.d(2),
                "apple_health",
                unit="bpm",
                recorded="2026-10-27T07:00:00-05:00",
                key="resting_hr|2026-10-28|",
            ),
        ]
        helpers.write_index(self.home, scenarios.mockup() + old)
        # one run, asserted before it is read, so two fail here rather than crash the unpacking (round 57)
        lines = runs(self.home)
        self.assertEqual(len(lines), 1, lines)
        line = lines[0]
        self.assertEqual((line["what"], line["remove"]), ("2 values", True))
        out, code = helpers.run(self.home, "undo", line["proposal"])
        self.assertEqual((code, out.get("undone")), (0, 2), out)
        self.assertNotIn("resting_hr", [r["id"] for r in card(self.home)["health"]["daily"]])

    def test_remove_is_refused_while_an_import_runs(self):
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(20, 60)]))
        rid = runs(self.home)[0]["proposal"]
        # the import's process is this one, named by a word its command line carries whatever runs the tests: the
        # program's own name. "unittest" is there under `python -m unittest` and not under tools/first_failure.py, so
        # every mutant run failed here on the engine as it is (round 54)
        with open("/proc/self/cmdline", "rb") as f:
            program = os.path.basename(f.read().split(b"\0", 1)[0].decode())
        status = {"state": "running", "message": "Importing", "pid": os.getpid(), "verb": program}
        store.Store(self.home).write_json("status.json", status)
        out, code = helpers.run(self.home, "undo", rid, check=False)
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], "An import is running. Remove this one when it finishes.")

    def test_forget_deletes_the_run_once_restore_is_gone(self):
        """A native import keeps no copy of its zip; once Restore is no longer offered, the run's own line (its file's
        name) goes too, as a removed document's stored copy does (round 25, item 26)."""
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(20, 60)]))
        rid = runs(self.home)[0]["proposal"]
        refused, code = helpers.run(self.home, "forget", rid, check=False)
        self.assertEqual(code, 1, refused)
        helpers.run(self.home, "undo", rid)
        out, code = helpers.run(self.home, "forget", rid)
        self.assertEqual((code, out.get("forgotten")), (0, 1), out)
        self.assertFalse(os.path.exists(os.path.join(self.home, "imports", f"{rid}.json")))


if __name__ == "__main__":
    unittest.main()


class ChainedRunsTest(unittest.TestCase):
    """Round 28, review #21: run 1 has 70 for the 20th to the 24th, run 2 has 55 for the 22nd to the 26th. Remove run 1,
    then run 2: run 1's 70s for the 22nd to the 24th never count again. Remove a run, import the same zip again, and
    Restore the first: nothing counts twice."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        self.assertEqual(
            helpers.run(self.home, "import-apple-health", ah.make_zip([hr(d, 70) for d in range(20, 25)]))[1], 0
        )
        self.one = runs(self.home)[0]["proposal"]
        self.assertEqual(
            helpers.run(self.home, "import-apple-health", ah.make_zip([hr(d, 55) for d in range(22, 27)]))[1], 0
        )
        self.two = runs(self.home)[0]["proposal"]

    def counted(self, home=None):
        record = Record(ah.entries(home or self.home), dt.date(2026, 10, 30))
        return sorted((e["date"][:10], e["value"]) for e in record.of("resting_hr"))

    def test_removing_both_brings_neither_back(self):
        helpers.run(self.home, "undo", self.one)
        helpers.run(self.home, "undo", self.two)
        self.assertEqual(self.counted(), [])

    def test_restore_skips_what_a_new_import_brought_again(self):
        zipped = ah.make_zip([hr(d, 60) for d in range(10, 13)])
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        helpers.run(home, "import-apple-health", zipped)
        first = runs(home)[0]["proposal"]
        helpers.run(home, "undo", first)
        helpers.run(home, "import-apple-health", zipped)
        helpers.run(home, "restore", first, check=False)
        days = [day for day, _ in self.counted(home)]
        self.assertEqual(days, sorted(set(days)))
        self.assertEqual(len(days), 3)


class RestoreBetweenChainedRunsTest(unittest.TestCase):
    """Round 35, B-1 (R30-B-7): Remove run 1, Restore it, then Remove run 2 left the 22nd to the 24th empty, where
    removing run 2 alone brings run 1's 70s back. Restore returns every value Remove took, the ones run 2 replaced
    included: they stay replaced while run 2 counts."""

    setUp = ChainedRunsTest.setUp
    counted = ChainedRunsTest.counted

    def test_restore_then_remove_the_later_run(self):
        helpers.run(self.home, "undo", self.one)
        helpers.run(self.home, "restore", self.one)
        self.assertEqual(
            self.counted(), [(f"2026-10-{d}", 70.0) for d in (20, 21)] + [(f"2026-10-{d}", 55.0) for d in range(22, 27)]
        )
        helpers.run(self.home, "undo", self.two)
        self.assertEqual(self.counted(), [(f"2026-10-{d}", 70.0) for d in range(20, 25)])
