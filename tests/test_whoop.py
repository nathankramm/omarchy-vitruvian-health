"""WHOOP's data export, read by Vitruvian itself (round 26, item 1, D238): synthetic zips built here with WHOOP's own
headers (tools/whoop_fixture.py); never a real export."""

import datetime as dt
import os
import sys
import tempfile
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
from vitruvian import store

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import whoop_fixture as wf  # noqa: E402

CDT = dt.timezone(dt.timedelta(hours=-5))
MADE = dt.datetime(2026, 10, 30, 9, 0)


def at(day, hour, minute=0, tz=CDT):
    return dt.datetime(2026, 10, day, hour, minute, tzinfo=tz)


def night(e, day, rhr=None, hrv=None, asleep=None, tz=CDT, zone=None):
    """The sleep that ends on Oct `day` and the cycle it starts: its recovery is read in that sleep."""
    onset, wake = at(day - 1, 22, 30, tz), at(day, 6, 45, tz)
    e.cycle(onset, wake, rhr=rhr, hrv=hrv, asleep=asleep, zone=zone)
    if asleep is not None:
        e.sleep(onset, wake, asleep, zone=zone)


def write(e, name="my_whoop_data_2026_10_30.zip", **kw):
    folder = tempfile.mkdtemp(prefix="whoop-", dir=os.environ["VITRUVIAN_HOME"])
    return e.write(os.path.join(folder, name), MADE, **kw)


def entries(home, metric=None):
    got, _ = store.Store(home).read_index()
    return [e for e in got if metric is None or e["metric"] == metric]


def values(home, metric):
    return sorted((e["date"], e["value"]) for e in entries(home, metric))


def month():
    e = wf.Export()
    for day in (20, 21, 22):
        night(e, day, rhr=50 + day, hrv=40 + day, asleep=400 + day)
    return e


class RecognizeTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()

    def test_add_hands_it_to_its_importer_whatever_its_name(self):
        out, _ = helpers.run(self.home, "add", write(month(), name="renamed by the user.zip"))
        self.assertEqual((out["kind"], out["name"]), ("import", "WHOOP"), out)
        self.assertEqual(out["command"][-2], "import-whoop")

    def test_in_a_folder_too(self):
        out, _ = helpers.run(self.home, "add", write(month(), folder="my_whoop_data/"))
        self.assertEqual(out.get("name"), "WHOOP", out)

    def test_by_its_headers_not_its_file_names(self):
        """A CSV named physiological_cycles.csv without WHOOP's columns is not a WHOOP export."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(folder, "my_whoop_data.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("physiological_cycles.csv", "date,weight\n2026-10-20,95\n")
        out, _ = helpers.run(self.home, "import-whoop", path, check=False)
        self.assertFalse(out.get("ok"), out)


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def run_import(self, path):
        out, code = helpers.run(self.home, "import-whoop", path)
        self.assertEqual(code, 0, out)
        return out

    def test_resting_heart_rate_hrv_as_rmssd_and_sleep(self):
        out = self.run_import(write(month()))
        self.assertEqual(out["added"], 9, out)
        self.assertEqual(values(self.home, "resting_hr"), [("2026-10-20", 70), ("2026-10-21", 71), ("2026-10-22", 72)])
        self.assertEqual(values(self.home, "hrv_rmssd"), [("2026-10-20", 60), ("2026-10-21", 61), ("2026-10-22", 62)])
        self.assertEqual(values(self.home, "hrv_sdnn"), [])
        self.assertEqual(
            values(self.home, "sleep_total"), [("2026-10-20", 420), ("2026-10-21", 421), ("2026-10-22", 422)]
        )
        self.assertTrue(all(e["source"] == "whoop" for e in entries(self.home) if e["metric"] != "height"))

    def test_keys_are_its_own(self):
        """WHOOP's keys never meet Apple's or Health Connect's, so neither supersedes the other."""
        self.run_import(write(month()))
        keys = [e["key"] for e in entries(self.home) if e.get("key")]
        self.assertTrue(keys and all(k.startswith("whoop|") for k in keys), keys)

    def test_a_nap_is_left_out(self):
        e = month()
        e.sleep(at(21, 14), at(21, 14, 40), 35, nap=True)
        out = self.run_import(write(e))
        self.assertEqual(dict(values(self.home, "sleep_total"))["2026-10-21"], 421)
        self.assertEqual(out["reasons"].get("nap"), 1, out)

    def test_workouts_and_journal_are_never_read(self):
        e = month()
        e.workout(at(21, 17), 45)
        e.journal(at(21, 22), "Did you drink any alcohol?")
        self.run_import(write(e))
        self.assertEqual(
            {x["metric"] for x in entries(self.home)}, {"height", "resting_hr", "hrv_rmssd", "sleep_total"}
        )

    def test_a_day_comes_from_its_cycles_own_zone(self):
        """A sleep that ends at 23:30 in Tokyo is that day there, whatever the computer's zone."""
        tokyo = dt.timezone(dt.timedelta(hours=9))
        e = wf.Export()
        onset, wake = at(19, 14, 0, tokyo), at(19, 23, 30, tokyo)
        e.cycle(onset, wake, rhr=55, hrv=50, asleep=480)
        e.sleep(onset, wake, 480)
        self.run_import(write(e))
        self.assertEqual(values(self.home, "resting_hr"), [("2026-10-19", 55)])
        self.assertEqual(values(self.home, "sleep_total"), [("2026-10-19", 480)])

    def test_every_zone_spelling(self):
        for zone in ("UTC-05:00", "-05:00", "UTC-5", "America/Chicago"):
            with self.subTest(zone=zone):
                home = helpers.new_home()
                e = wf.Export()
                night(e, 20, rhr=60, zone=zone)
                out, _ = helpers.run(home, "import-whoop", write(e))
                self.assertEqual(out.get("added"), 1, out)

    def test_the_export_day_is_left_out(self):
        e = month()
        night(e, 30, rhr=60, hrv=50, asleep=400)
        out = self.run_import(write(e))
        self.assertNotIn("2026-10-30", [d for d, _ in values(self.home, "resting_hr")])
        # the cycle (its heart rate and HRV) and the sleep
        self.assertEqual(out["reasons"].get("export day"), 2, out)

    def test_a_bad_row_is_skipped_and_counted(self):
        e = month()
        night(e, 23, rhr=60, zone="UTC+99:00")
        e.cycle(at(23, 22), None, rhr=61)
        out = self.run_import(write(e))
        self.assertEqual(len(values(self.home, "resting_hr")), 3)
        self.assertGreaterEqual(out["skipped"], 2, out)

    def test_a_second_import_adds_only_what_is_new(self):
        path = write(month())
        self.run_import(path)
        out = self.run_import(path)
        self.assertEqual((out["added"], out["unchanged"]), (0, 9), out)


class OneSourceADayTest(unittest.TestCase):
    """WHOOP's own export and WHOOP's values in an Apple Health export never count one day twice (round 26)."""

    def test_the_30_day_average_counts_each_day_once(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        e = wf.Export()
        for day in (20, 21, 22):
            night(e, day, rhr=60)
        helpers.run(home, "import-whoop", write(e))
        hr = ah.HK + "RestingHeartRate"
        apple = [
            ah.rec(hr, "60", f"2026-10-{d} 07:00:00 -0500", unit="count/min", source="WHOOP") for d in (21, 22, 23)
        ]
        helpers.run(home, "import-apple-health", ah.make_zip(apple))
        card, _ = helpers.run(home, "card")
        row = next(r for r in card["health"]["daily"] if r["id"] == "resting_hr")
        self.assertEqual(row["mean30"], "60 bpm")
        helpers.run(home, "plan-brief")
        import json

        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            daily = next(r for r in json.load(f)["daily_ideals"] if r["id"] == "resting_hr")
        self.assertEqual(daily["readings_30_days"], 4)


class DefinitionsTest(unittest.TestCase):
    def test_definitions_name_it_where_it_brings_a_value_and_say_which_hrv(self):
        groups = helpers.run(helpers.new_home(), "card")[0]["reference"]["groups"]
        refs = {r["id"]: r for g in groups for r in g["rows"]}
        for mid in ("resting_hr", "hrv_rmssd", "sleep_total"):
            self.assertIn("WHOOP export", refs[mid]["comes_from"])
        for mid in ("hrv_sdnn", "steps", "weight"):
            self.assertNotIn("WHOOP", refs[mid]["comes_from"])
        self.assertIn("RMSSD", refs["hrv_rmssd"]["measure"])
        self.assertIn("SDNN", refs["hrv_sdnn"]["measure"])


if __name__ == "__main__":
    unittest.main()
