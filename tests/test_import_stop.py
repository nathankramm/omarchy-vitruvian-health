"""Round 38, D2-8: a padded export.xml (3 GB of spaces in an 8.5 MB zip) kept "Importing … %" up for as long as its
author chose, and with it every other import and Delete everything refused. A running import now has a way out on its
own line, Stop import, which signals only the import's own process; the import ends saving nothing. Every export is
synthetic, and every process here is the test's own."""

import json
import os
import subprocess
import sys
import time
import unittest
import zipfile

import helpers
import scenarios
from test_apple_health import EXPORT_DAY, HK, entries, rec
from vitruvian import activity, cli, store, verbs_add

ENGINE = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")


def _write_status(home, status):
    os.makedirs(home, mode=0o700, exist_ok=True)
    with open(os.path.join(home, "status.json"), "w", encoding="utf-8") as f:
        json.dump(status, f)


def _stand_in(marker):
    """A process of the test's own: bash stays the process, with `marker` on its command line."""
    proc = subprocess.Popen(["bash", "-c", "sleep 60; true", marker])
    for _ in range(100):
        with open(f"/proc/{proc.pid}/cmdline", "rb") as f:
            if marker.encode() in f.read():
                break
        time.sleep(0.02)
    return proc


def long_export(records=1_200_000):
    """An Apple Health export long enough to be read for a few seconds: a summary a day, then one weigh-in."""
    folder = os.path.join(os.environ["VITRUVIAN_HOME"], f"long-{os.getpid()}-{time.monotonic_ns()}")
    os.makedirs(folder)
    path = os.path.join(folder, "export.zip")
    head = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>\n'
        f'<HealthData locale="en_US">\n <ExportDate value="{EXPORT_DAY}"/>\n'
    )
    summary = ' <ActivitySummary dateComponents="2026-10-01" activeEnergyBurned="0" appleExerciseTime="0"/>\n'
    weigh_in = " " + rec(HK + "BodyMass", "200", "2026-10-20 07:00:00 -0500", unit="lb", source="Scale") + "\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        with z.open("apple_health_export/export.xml", "w") as out:
            out.write(head.encode())
            block = (summary * 10_000).encode()
            for _ in range(records // 10_000):
                out.write(block)
            out.write((weigh_in + "</HealthData>\n").encode())
    return path


def _env(home):
    return {
        **os.environ,
        "VITRUVIAN_HOME": home,
        "VITRUVIAN_TODAY": "2026-10-30",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TZ": "America/Chicago",
        "VITRUVIAN_DRY_LAUNCH": "1",
    }


class LineTest(unittest.TestCase):
    def test_a_running_import_names_its_way_out(self):
        home = helpers.new_home()
        _write_status(home, {"state": "running", "name": "export.zip", "progress": 0.4})
        line = activity.importing_line(store.Store(home))
        self.assertEqual(line["action"], "import-stop")
        self.assertEqual(line["link"], activity.STOP_IMPORT)
        _write_status(home, {"state": "starting", "name": "export.zip"})
        self.assertEqual(activity.importing_line(store.Store(home))["action"], "import-stop")

    def test_delete_everything_names_it(self):
        self.assertIn("Stop it", cli.IMPORT_RUNNING)


class StopVerbTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_only_the_imports_own_process_is_stopped(self):
        proc = _stand_in("import-apple-health")
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        _write_status(self.home, {"state": "running", "pid": proc.pid, "verb": "import-apple-health"})
        out, code = helpers.run(self.home, "import-stop")
        self.assertEqual((code, out["stopped"]), (0, True), out)
        self.assertEqual(proc.wait(timeout=10), -15)

    def test_a_process_without_the_imports_verb_is_left_alone(self):
        proc = _stand_in("something-else")
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        for verb in ("import-apple-health", "", "something-else"):
            _write_status(self.home, {"state": "running", "pid": proc.pid, "verb": verb})
            out, _ = helpers.run(self.home, "import-stop")
            self.assertFalse(out["stopped"], verb)
        self.assertIsNone(proc.poll())

    def test_nothing_running_is_nothing_stopped(self):
        out, code = helpers.run(self.home, "import-stop")
        self.assertEqual((code, out["stopped"]), (0, False))


class StopsTheJobTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_stopped_import_saves_nothing_and_says_so(self):
        path = long_export()
        job = subprocess.Popen([ENGINE, "import-apple-health", path], env=_env(self.home), stdout=subprocess.PIPE)
        self.addCleanup(job.wait)
        self.addCleanup(job.kill)
        status_path = os.path.join(self.home, "status.json")
        deadline = time.monotonic() + 30
        status = {}
        while time.monotonic() < deadline and not (status.get("progress") or 0) > 0:
            time.sleep(0.02)
            try:
                with open(status_path, encoding="utf-8") as f:
                    status = json.load(f)
            except (OSError, ValueError):
                status = {}
        self.assertGreater(status.get("progress") or 0, 0, "the import never got going")
        out, _ = helpers.run(self.home, "import-stop")
        self.assertTrue(out["stopped"], out)
        job.communicate(timeout=60)
        with open(status_path, encoding="utf-8") as f:
            status = json.load(f)
        self.assertEqual((status["state"], status["message"]), ("failed", verbs_add.STOPPED_BY_YOU))
        self.assertEqual(entries(self.home, "weight"), [])
        card, _ = helpers.run(self.home, "card")
        self.assertEqual(card["activity"]["text"], verbs_add.STOPPED_BY_YOU)


if __name__ == "__main__":
    sys.exit(unittest.main())
