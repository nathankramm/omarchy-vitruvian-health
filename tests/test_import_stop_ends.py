"""Round 40, M20 (R27-D7, R38-D2-8): an 18 KB crafted Health Connect.zip whose table lacked a column was counted
whole before the row bound, at 99.6% CPU, and Stop import answered "stopped" while SQLite held the signal, so Delete
everything was refused for as long as it ran. The skipped table is counted within the file's bytes now (refused in under
a second), and an import still reading 3 s after Stop import is ended outright; one writing its values is left to finish
them. Every value is synthetic."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import helpers
from vitruvian import health_connect, imports, verbs_add

HOLDS_ON = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"


def stuck_import(home, writing=False):
    """A stand-in for an import held in SQLite's code: it ignores SIGTERM, and carries the import's verb."""
    proc = subprocess.Popen([sys.executable, "-c", HOLDS_ON, "import-health-connect"])
    status = {"state": "running", "message": "Importing", "pid": proc.pid, "verb": "import-health-connect"}
    status |= {"run": "run-1", "name": "Health Connect", "progress": 0.4}
    if writing:
        status["writing"] = True
    os.makedirs(home, mode=0o700, exist_ok=True)
    with open(os.path.join(home, "status.json"), "w", encoding="utf-8") as f:
        json.dump(status, f)
    return proc


def ended(proc, seconds=5):
    """The stand-in's exit code, or None while it still runs: a test fails on an import left running, never crashes
    on the wait (round 57: the mutant run counts only a failed assertion as a kill)."""
    try:
        return proc.wait(timeout=seconds)
    except subprocess.TimeoutExpired:
        return None


class SkippedTableBoundTest(unittest.TestCase):
    def test_a_table_it_skips_is_counted_within_the_files_bytes(self):
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "hc.db")
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        # sleep_stages_table with its layout changed: a column it needs is missing, so it is skipped, and counted
        db.executescript("CREATE TABLE sleep_stages_table (start_time INT, end_time INT);")
        db.execute(
            "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 100)"
            " INSERT INTO sleep_stages_table SELECT 1, 2 FROM c"
        )
        db.commit()
        with self.assertRaises(health_connect.NotAnExport):
            health_connect.Tables(db, imports.Stats(), db_bytes=8 * 50)
        stats = imports.Stats()
        health_connect.Tables(db, stats, db_bytes=8 * 100)


class StopEndsItTest(unittest.TestCase):
    def test_an_import_held_in_its_reading_is_ended(self):
        home = helpers.new_home()
        proc = stuck_import(home)
        try:
            out, code = helpers.run(home, "import-stop")
            self.assertEqual((code, out["stopped"]), (0, True), out)
            self.assertEqual(ended(proc), -9, "the import still reading ran on after Stop import")
            with open(os.path.join(home, "status.json"), encoding="utf-8") as f:
                status = json.load(f)
            self.assertEqual((status["state"], status["message"]), ("failed", verbs_add.STOPPED_BY_YOU))
            out, code = helpers.run(home, "delete-all", "--confirm", "delete")
            self.assertEqual(code, 0, out)
        finally:
            proc.kill()
            proc.wait()

    def test_one_writing_its_values_is_left_to_finish(self):
        home = helpers.new_home()
        proc = stuck_import(home, writing=True)
        try:
            helpers.run(home, "import-stop")
            self.assertIsNone(proc.poll())
        finally:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    unittest.main()
