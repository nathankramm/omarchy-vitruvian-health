"""Records says what each import did (round 78, items 103–104): a source's line dates its last real import, or says
nothing was imported yet; a file not imported says why in a few words and its Remove takes out its line only; every
import's line says the days its file held."""

import datetime as dt
import json
import os
import sys
import tempfile
import unittest

import helpers
import scenarios
from vitruvian import apple_health, health_auto_export, import_runs, store, verbs_add, whoop

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

TODAY = dt.date(2026, 10, 30)
VERB = "import-health-auto-export"
# 0.1.23's refusal of a summarized file, as a run's line from then keeps it
SUMMARIZED_0_1_23 = (
    "This file was exported with Summarize Data on, which averages readings together. In Health Auto Export, turn "
    "Summarize Data off (in Quick Export, choose Detailed), then export again and add the new file."
)


def home_with_height():
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    return home


def write(e, name="HealthAutoExport-2026-09-30-2026-10-30.json"):
    folder = tempfile.mkdtemp(prefix="hae-", dir=os.environ["VITRUVIAN_HOME"])
    path = e.write(os.path.join(folder, name))
    stamp = dt.datetime.combine(TODAY, dt.time(9)).timestamp()
    os.utime(path, (stamp, stamp))
    return path


def version_1():
    e = hf.summary_month(TODAY)
    e.workout(name="Running", start="2026-10-21 07:00:00 -0500", end="2026-10-21 07:30:00 -0500")
    return e


def run_import(home, path):
    return helpers.run(home, VERB, path, check=False)


def source(home, today="2026-10-30"):
    card, _ = helpers.run(home, "card", today=today)
    groups = [g for g in card["records"]["groups"] if g["id"] == "imports"]
    return groups[0]["sources"][0] if groups else None


def old_log(home, run, message, finished):
    """A run's line as an earlier version wrote it."""
    os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
    line = {
        "format": 1,
        "id": run,
        "source": "health_auto_export",
        "name": "HealthAutoExport-2026-11-20-2026-12-19.json",
    }
    line.update({"started": finished, "finished": finished, "state": "failed", "message": message})
    with open(os.path.join(home, "imports", f"{run}.json"), "w", encoding="utf-8") as f:
        json.dump(line, f)


class NotImportedTest(unittest.TestCase):
    def test_a_refused_file_is_no_import(self):
        home = home_with_height()
        _, code = run_import(home, write(version_1()))
        self.assertNotEqual(code, 0)
        line = source(home)
        self.assertEqual(line["text"], "Health Auto Export \u00b7 nothing imported yet")
        (run,) = line["runs"]
        self.assertEqual((run["what"], run.get("why"), run.get("days")), ("Not imported", "Version 1", ""))
        self.assertEqual((run["remove"], run["remove_ask"]), (True, "Remove this line?"))

    def test_a_refusal_from_0_1_23_says_why_too(self):
        home = home_with_height()
        old_log(home, "01KCVZ0000000000000000AAAA", SUMMARIZED_0_1_23, "2026-10-20T02:36:00-05:00")
        (run,) = source(home)["runs"]
        self.assertEqual((run["what"], run.get("why")), ("Not imported", "Summarize Data was on"))

    def test_the_last_import_is_the_last_that_brought_values(self):
        """A file refused after a real import never dates the source's line."""
        home = home_with_height()
        run_import(home, write(hf.summary_month(TODAY)))
        old_log(home, "01KCVZ0000000000000000BBBB", health_auto_export.TOO_LARGE, "2026-11-03T09:00:00-06:00")
        line = source(home, today="2026-11-04")
        self.assertEqual(line["text"], "Health Auto Export \u00b7 last import Oct 30")
        self.assertEqual([r["what"] for r in line["runs"]], ["Not imported", "90 values"])
        self.assertEqual(line["runs"][0].get("why"), "too big")

    def test_a_file_that_brought_nothing_is_no_import(self):
        """Its only day is the day it was made, which is left out: "Nothing new", and no import yet."""
        home = home_with_height()
        run_import(home, write(hf.Export().day("step_count", TODAY, 900, None)))
        line = source(home)
        self.assertEqual(line["text"], "Health Auto Export \u00b7 nothing imported yet")
        self.assertEqual([r["what"] for r in line["runs"]], ["Nothing new"])

    def test_values_that_wait_to_be_checked_are_an_import(self):
        """HRV no Apple Watch wrote waits to be checked (round 29): the file was imported."""
        home = home_with_height()
        e = hf.Export().day("heart_rate_variability", dt.date(2026, 10, 21), 45, None, source="Test Phone App")
        out, _ = run_import(home, write(e))
        self.assertEqual((out.get("added"), out.get("held")), (0, 1), out)
        self.assertEqual(source(home)["text"], "Health Auto Export \u00b7 last import Oct 30")

    def test_remove_takes_out_the_line_only(self):
        home = home_with_height()
        run_import(home, write(hf.summary_month(TODAY)))
        run_import(home, write(version_1(), name="second.json"))
        index = os.path.join(home, "index.jsonl")
        with open(index, "rb") as f:
            before = f.read()
        refused = next(r for r in source(home)["runs"] if r["what"] == "Not imported")
        out, code = helpers.run(home, "undo", refused["proposal"])
        self.assertEqual((code, out.get("forgotten")), (0, 1), out)
        with open(index, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual([r["what"] for r in source(home)["runs"]], ["90 values"])

    def test_remove_on_a_refused_line_never_reaches_another_runs_line(self):
        home = home_with_height()
        out, _ = run_import(home, write(hf.summary_month(TODAY)))
        kept = source(home)["runs"][0]["proposal"]
        out, code = helpers.run(home, "undo", "01KCVZ0000000000000000CCCC", check=False)
        self.assertNotEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(home, "imports", f"{kept}.json")))

    def test_each_refusal_said_now_has_its_few_words(self):
        said = {
            health_auto_export.TOO_LARGE: "too big",
            health_auto_export.VERSION_1: "Version 1",
            # by getattr: on an engine without them, a failure, never an error (round 78)
            getattr(health_auto_export, "COARSE", "This file adds up readings by week or month."): (
                "added up by week or month"
            ),
            health_auto_export.NOT_VERSION_2: "not in Version 2's format",
            verbs_add.STOPPED_BY_YOU: "you stopped it",
            verbs_add.DAMAGED_ZIP.format(export=apple_health.EXPORT): "the zip is damaged",
            f"This file is not {whoop.EXPORT}.": "not an export Vitruvian reads",
            verbs_add.cannot_read(apple_health, EOFError()): "the file ends early",
            "Something new went wrong.": "it couldn't be read",
        }
        why_not = getattr(import_runs, "why_not", lambda message: None)
        for message, words in said.items():
            with self.subTest(message=message):
                self.assertEqual(why_not(message), words)


class DaysTest(unittest.TestCase):
    def test_an_import_says_the_days_its_file_held(self):
        home = home_with_height()
        path = write(hf.summary_month(TODAY))
        run_import(home, path)
        run_import(home, path)
        line = source(home)
        self.assertEqual([r["what"] for r in line["runs"]], ["Nothing new", "90 values"])
        self.assertEqual([r.get("days") for r in line["runs"]], ["From Sep 30 to Oct 29, 30 days"] * 2)

    def test_one_day(self):
        home = home_with_height()
        run_import(home, write(hf.Export().day("step_count", dt.date(2026, 10, 21), 7100, None)))
        self.assertEqual(source(home)["runs"][0].get("days"), "On Oct 21")

    def test_a_run_from_before_says_the_days_of_its_values(self):
        """A line an earlier version wrote keeps no days: its values' own."""
        home = home_with_height()
        run_import(home, write(hf.summary_month(TODAY)))
        (run,) = source(home)["runs"]
        path = os.path.join(home, "imports", f"{run['proposal']}.json")
        line = store.Store(home).read_json(path)
        line.pop("days", None)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(line, f)
        self.assertEqual(source(home)["runs"][0].get("days"), "From Sep 30 to Oct 29, 30 days")


if __name__ == "__main__":
    unittest.main()
