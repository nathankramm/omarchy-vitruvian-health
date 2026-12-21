"""Android Health Connect import (D140, D198): synthetic Health Connect.zip files built here in the
layout of a real export Health Connect made (tools/health_connect_fixture.py); never a real export."""

import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
from vitruvian import health_connect, store

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import health_connect_fixture as hcf  # noqa: E402

CDT = dt.timezone(dt.timedelta(hours=-5))
MADE = dt.datetime(2026, 10, 30, 8, 0)


def at(day, hour, minute=0, tz=CDT):
    return dt.datetime(2026, 10, day, hour, minute, tzinfo=tz)


def zip_path(name="Health Connect.zip"):
    folder = tempfile.mkdtemp(prefix="hc-", dir=os.environ["VITRUVIAN_HOME"])
    return os.path.join(folder, name)


def write(export, name="Health Connect.zip", sql=()):
    return export.write(zip_path(name), MADE, sql)


def run_import(home, path):
    return helpers.run(home, "import-health-connect", path, check=False)


def entries(home, metric=None):
    got, _ = store.Store(home).read_index()
    return [e for e in got if metric is None or e["metric"] == metric]


def values(home, metric):
    return [(e["date"], e["value"]) for e in entries(home, metric)]


class RecognizeTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()

    def test_recognized_by_content_not_name(self):
        e = hcf.Export()
        e.weight(at(28, 7), 95000.0, e.app("com.example.scale", "Scale App"))
        self.assertTrue(health_connect.is_export(write(e, name="renamed by the user.zip")))

    def test_add_hands_it_to_its_importer(self):
        """D198: a dropped or picked Health Connect.zip starts the import job, as Apple's export.zip does."""
        e = hcf.Export()
        e.weight(at(28, 7), 95000.0, e.app("com.example.scale", "Scale App"))
        out, _ = helpers.run(self.home, "add", write(e, name="renamed by the user.zip"))
        self.assertEqual((out["kind"], out["name"]), ("import", "Health Connect"))
        self.assertEqual(out["command"][-2], "import-health-connect")

    def test_an_apple_export_still_goes_to_the_apple_importer(self):
        z = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        out, _ = helpers.run(self.home, "add", z)
        self.assertEqual((out["name"], out["command"][-2]), ("Apple Health", "import-apple-health"))

    def _refused(self, path):
        """Not Health Connect's: never its importer (round 26: any other zip is opened safely, for the agent)."""
        out, _ = helpers.run(self.home, "add", path, check=False)
        self.assertNotIn("import-health-connect", out.get("command", []), out)

    def test_not_an_export(self):
        real = write(hcf.Export())
        with zipfile.ZipFile(real) as z:
            db = z.read(hcf.MEMBER)
        for members in (
            [("health_connect.db", db)],  # another name
            [(hcf.MEMBER, b"not a database at all")],  # not SQLite
        ):
            path = zip_path("Health Connect.zip")
            with zipfile.ZipFile(path, "w") as z:
                for name, data in members:
                    z.writestr(name, data)
            self.assertFalse(health_connect.is_export(path), members[0][0])
            self._refused(path)
            out, code = run_import(self.home, path)
            self.assertEqual(code, 1, out)

    def test_a_database_with_no_health_connect_table_fails_the_job_visibly(self):
        """An SQLite file under the right name is still refused when none of its tables is Health Connect's."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        db_path = os.path.join(folder, hcf.MEMBER)
        db = sqlite3.connect(db_path)
        db.execute("CREATE TABLE notes (row_id INTEGER PRIMARY KEY, body TEXT)")
        db.commit()
        db.close()
        path = zip_path()
        with zipfile.ZipFile(path, "w") as z:
            z.write(db_path, hcf.MEMBER)
        self.assertTrue(health_connect.is_export(path), "the header and the name pass at Add")
        out, code = run_import(self.home, path)
        self.assertEqual(code, 1, out)
        with open(os.path.join(self.home, "status.json")) as f:
            status = json.load(f)
        self.assertEqual(status["state"], "failed")
        # the user reads why and what to do (round 26, F13: the cause went nowhere)
        self.assertEqual(
            status["message"],
            "Vitruvian could not read this Health Connect export: no Health Connect table. Export it again and add "
            "the new zip.",
        )
        with self.assertRaisesRegex(health_connect.NotAnExport, "no Health Connect table"):
            health_connect.parse(path, lambda share: None)
        self.assertEqual(entries(self.home), [])

    def test_a_table_missing_a_column_is_counted_and_the_rest_imports(self):
        """A table whose layout changed is not read: its rows are skipped under the column it lacks."""
        e = hcf.Export()
        fit = e.app("com.example.fit", "Fit")
        e.steps(at(28, 9), at(28, 10), 900, fit)
        e.steps(at(27, 9), at(27, 10), 800, fit)
        e.weight(at(28, 7), 95000.0, fit)
        out, code = run_import(self.home, write(e, sql=["ALTER TABLE steps_record_table DROP COLUMN count"]))
        self.assertEqual(code, 0, out)
        self.assertEqual((out["added"], out["skipped"]), (1, 2))
        self.assertEqual(out["reasons"], {"no steps_record_table.count": 2})
        self.assertEqual([e["metric"] for e in entries(self.home)], ["weight"])


class MissingTableTest(unittest.TestCase):
    """D140's open question, settled: a kind never recorded may have no table, and is no records."""

    def setUp(self):
        self.home = helpers.new_home()
        self.e = hcf.Export()
        self.fit = self.e.app("com.example.fit", "Fit")

    def imported(self, drop):
        out, code = run_import(self.home, write(self.e, sql=[f"DROP TABLE {table}" for table in drop]))
        self.assertEqual(code, 0, out)
        return out

    def test_a_missing_data_table_is_no_records_of_that_kind(self):
        self.e.weight(at(28, 7), 95000.0, self.fit)
        self.e.instant("resting_heart_rate_record_table", at(28, 6), 58, self.fit)
        out = self.imported(
            (
                "steps_record_table",
                "blood_pressure_record_table",
                "vo2_max_record_table",
                "height_record_table",
                "heart_rate_variability_rmssd_record_table",
                "sleep_session_record_table",
                "sleep_stages_table",
            )
        )
        self.assertEqual((out["added"], out["skipped"]), (2, 0))
        self.assertEqual(sorted(e["metric"] for e in entries(self.home)), ["resting_hr", "weight"])

    def test_every_table_but_one_missing_still_imports_it(self):
        for table, _column, _metric, _unit in health_connect.INSTANTS:
            self.e.instant(table, at(28, 7), 1.8 if table == "height_record_table" else 50.0, self.fit)
        self.e.blood_pressure(at(28, 7), 120.0, 80.0, self.fit)
        self.e.steps(at(28, 9), at(28, 10), 900, self.fit)
        self.e.sleep(at(27, 23), at(28, 6), self.fit)
        self.imported([t for t in health_connect.NEEDED if t not in ("steps_record_table", "application_info_table")])
        self.assertEqual(values(self.home, "steps"), [("2026-10-28", 900.0)])

    def test_no_app_table_keeps_the_records_without_a_source_name(self):
        self.e.weight(at(28, 7), 95000.0, self.fit)
        self.imported(("application_info_table",))
        self.assertEqual([(e["value"], e["source_name"]) for e in entries(self.home, "weight")], [(95.0, "")])

    def test_no_stages_table_counts_each_session_whole(self):
        self.e.sleep(at(27, 23), at(28, 6), self.fit, [(at(27, 23), at(28, 5), 4)])
        self.imported(("sleep_stages_table",))
        self.assertEqual(values(self.home, "sleep_total"), [("2026-10-28", 420.0)])

    def test_only_the_app_table_is_an_export_with_nothing_in_it(self):
        out = self.imported([t for t in health_connect.NEEDED if t != "application_info_table"])
        self.assertEqual((out["added"], out["skipped"]), (0, 0))
        self.assertEqual(entries(self.home), [])


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())
        self.e = hcf.Export()
        self.fit = self.e.app("com.google.android.apps.fitness", "Fit")
        self.watch = self.e.app("com.example.watch", "Watch")

    def imported(self, sql=()):
        out, code = run_import(self.home, write(self.e, sql=sql))
        self.assertEqual(code, 0, out)
        return out

    def test_units_sources_and_keys(self):
        self.e.weight(at(20, 23, 30), 95300.0, self.fit)
        self.e.blood_pressure(at(21, 7), 128.0, 82.0, self.e.app("com.example.cuff", ""))
        self.e.instant("vo2_max_record_table", at(21, 8), 44.1, self.watch)
        self.e.instant("height_record_table", at(1, 8), 1.85, self.fit)
        self.e.instant("height_record_table", at(2, 8), 1.88, self.fit)
        self.e.instant("heart_rate_variability_rmssd_record_table", at(21, 4), 50.0, self.watch)
        self.e.instant("heart_rate_variability_rmssd_record_table", at(21, 5), 60.0, self.watch)
        self.imported()
        w = entries(self.home, "weight")
        self.assertEqual([(e["date"], e["value"]) for e in w], [("2026-10-20T23:30:00-05:00", 95.3)])
        # the app by its kind, never its name (round 79, item 112)
        fit = helpers.token("another app", "Fit")
        self.assertEqual((w[0]["source"], w[0]["source_name"]), ("health_connect", fit))
        self.assertEqual(w[0]["key"], f"health_connect|weight|2026-10-20T23:30:00-05:00|{fit}")
        self.assertEqual(w[0]["orig"], {"value": "95.3", "unit": "kg"})
        bp = entries(self.home, "bp_systolic")
        self.assertEqual([e["value"] for e in bp], [128.0])
        self.assertEqual(
            bp[0]["source_name"], helpers.token("another app", "com.example.cuff"), "no app name: the package"
        )
        self.assertEqual([e["value"] for e in entries(self.home, "bp_diastolic")], [82.0])
        self.assertEqual([e["value"] for e in entries(self.home, "vo2max")], [44.1])
        h = [e for e in entries(self.home, "height") if e["source"] == "health_connect"]
        self.assertEqual([e["value"] for e in h], [188.0])
        self.assertEqual(values(self.home, "hrv_rmssd"), [("2026-10-21", 55.0)])
        self.assertEqual(entries(self.home, "hrv_sdnn"), [])

    def test_a_stamp_keeps_its_milliseconds(self):
        """A real export's times carry milliseconds (D197): the stamp keeps them, so a re-import matches it."""
        self.e.weight(at(20, 7).replace(second=35, microsecond=153000), 95300.0, self.fit)
        self.imported()
        w = entries(self.home, "weight")
        self.assertEqual(w[0]["date"], "2026-10-20T07:00:35.153000-05:00")
        out = self.imported()
        self.assertEqual((out["added"], out["unchanged"]), (0, 1))

    def test_the_day_is_the_rows_own_local_day(self):
        tokyo = dt.timezone(dt.timedelta(hours=9))
        self.e.instant("resting_heart_rate_record_table", at(21, 0, 30, tokyo), 60, self.watch)
        self.e.instant("resting_heart_rate_record_table", at(21, 7), 56, self.fit)
        self.e.instant("resting_heart_rate_record_table", at(21, 6), 58, self.watch)
        self.imported()
        # 00:30 in Tokyo on the 21st is the 20th in UTC; the day is Tokyo's. The day takes one source (round 26): the
        # watch, with two readings that day, averages 59; the band's 56 is never mixed in
        self.assertEqual(values(self.home, "resting_hr"), [("2026-10-21", 59.0)])

    def test_steps_keep_the_app_with_the_highest_total(self):
        self.e.steps(at(20, 9), at(20, 10), 3000, self.fit)
        self.e.steps(at(20, 12), at(20, 13), 2000, self.fit)
        self.e.steps(at(20, 9), at(20, 18), 4800, self.watch)
        self.e.steps(at(21, 9), at(21, 18), 6100, self.watch)
        self.e.steps(at(21, 9), at(21, 10), 900, self.fit)
        self.imported()
        steps = entries(self.home, "steps")
        self.assertEqual(
            [(e["date"], e["value"], helpers.device(e["source_name"], "Fit", "Watch")) for e in steps],
            [
                ("2026-10-20", 5000.0, "Fit"),
                ("2026-10-21", 6100.0, "Watch"),
            ],
        )

    def test_sleep_sums_asleep_stages_or_counts_a_whole_session(self):
        start = at(19, 22, 45)
        self.e.sleep(
            start,
            at(20, 6, 45),
            self.watch,
            [
                (start, at(19, 23, 0), 7),  # awake in bed
                (at(19, 23, 0), at(20, 1, 0), 4),  # light 120
                (at(20, 1, 0), at(20, 2, 0), 5),  # deep 60
                (at(20, 2, 0), at(20, 2, 20), 1),  # awake
                (at(20, 2, 20), at(20, 4, 0), 6),  # REM 100
                (at(20, 4, 0), at(20, 4, 10), 3),  # out of bed
                (at(20, 4, 10), at(20, 4, 20), 0),  # unknown
                (at(20, 4, 20), at(20, 6, 30), 2),  # sleeping 130
            ],
        )
        self.e.sleep(at(20, 23, 0), at(21, 7, 0), self.watch)  # no stages: the whole 480
        self.e.sleep(at(20, 22, 0), at(21, 6, 0), self.fit)  # one night only: not the D29 source
        self.imported()
        self.assertEqual(values(self.home, "sleep_total"), [("2026-10-20", 410.0), ("2026-10-21", 480.0)])

    def test_the_source_with_staged_nights_wins(self):
        """D142, per night since round 25: the staged night beats the other app's session that night, and the
        nights only the other app recorded keep its sessions."""
        for day in (18, 19, 20):
            self.e.sleep(at(day - 1, 22), at(day, 7), self.fit)
        self.e.sleep(at(19, 23), at(20, 6), self.watch, [(at(19, 23), at(20, 5), 4)])
        self.imported()
        self.assertEqual(
            [
                (e["date"], e["value"], helpers.device(e["source_name"], "Fit", "Watch"))
                for e in entries(self.home, "sleep_total")
            ],
            [("2026-10-18", 540.0, "Fit"), ("2026-10-19", 540.0, "Fit"), ("2026-10-20", 360.0, "Watch")],
        )

    def test_a_day_with_stages_drops_a_session_without(self):
        """D140: a staged night and an unstaged nap ending the same day: the stages only."""
        self.e.sleep(at(19, 23), at(20, 6), self.watch, [(at(19, 23), at(20, 5), 4)])
        self.e.sleep(at(20, 14), at(20, 15), self.watch)
        self.imported()
        self.assertEqual(values(self.home, "sleep_total"), [("2026-10-20", 360.0)])

    def test_with_no_stages_anywhere_the_most_nights_win(self):
        """Per night since round 25: each night keeps its one source; the long session ends a night of its own."""
        for day in (18, 19):
            self.e.sleep(at(day - 1, 23), at(day, 5), self.fit)
        self.e.sleep(at(19, 20), at(20, 10), self.watch)
        self.imported()
        self.assertEqual(
            values(self.home, "sleep_total"), [("2026-10-18", 360.0), ("2026-10-19", 360.0), ("2026-10-20", 840.0)]
        )

    def test_a_night_on_both_goes_to_the_source_with_more_nights(self):
        """D29's rule within a night: the app with more nights, then more minutes, then by name."""
        for day in (18, 19):
            self.e.sleep(at(day - 1, 23), at(day, 5), self.fit)
        self.e.sleep(at(18, 22), at(19, 7), self.watch)
        self.imported()
        self.assertEqual(values(self.home, "sleep_total"), [("2026-10-18", 360.0), ("2026-10-19", 360.0)])

    def test_the_export_day_is_skipped(self):
        self.e.weight(at(29, 7), 95000.0, self.fit)
        self.e.weight(at(30, 6), 94800.0, self.fit)
        self.e.sleep(at(29, 23), at(30, 7), self.watch)
        out = self.imported()
        self.assertEqual([e["value"] for e in entries(self.home, "weight")], [95.0])
        self.assertEqual(entries(self.home, "sleep_total"), [])
        self.assertEqual(out["reasons"].get("export day"), 2)

    def test_a_row_without_a_time_zone_is_skipped(self):
        self.e.weight(at(28, 7), 95000.0, self.fit)
        self.e.weight(at(27, 7), 95200.0, self.fit)
        out = self.imported(sql=[f"UPDATE weight_record_table SET zone_offset = NULL WHERE weight = {95200.0}"])
        self.assertEqual([e["value"] for e in entries(self.home, "weight")], [95.0])
        self.assertEqual(out["reasons"].get("no time"), 1)

    def test_no_body_fat_or_lean_mass(self):
        """D141: a scale's body fat and lean mass stay out; its weight comes in."""
        self.e.instant("body_fat_record_table", at(28, 7), 19.4, self.fit)
        self.e.instant("lean_body_mass_record_table", at(28, 7), 77800.0, self.fit)
        self.e.weight(at(28, 7), 96000.0, self.fit)
        out = self.imported()
        self.assertEqual(out["added"], 1)
        self.assertEqual(entries(self.home, "body_fat_pct"), [])
        self.assertEqual(entries(self.home, "lean_mass"), [])

    def test_reimport_is_idempotent_and_apple_stays_apart(self):
        self.e.weight(at(28, 7), 95000.0, self.fit)
        self.e.steps(at(28, 9), at(28, 18), 7000, self.watch)
        self.imported()
        out = self.imported()
        self.assertEqual((out["added"], out["updated"], out["unchanged"]), (0, 0, 2))
        apple = ah.make_zip([ah.rec(ah.HK + "StepCount", "6500", "2026-10-28 10:00:00 -0500", unit="count")])
        ah.run_import(self.home, apple)
        steps = sorted((e["source"], e["value"], e["supersedes"]) for e in entries(self.home, "steps"))
        self.assertEqual(steps, [("apple_health", 6500.0, None), ("health_connect", 7000.0, None)])

    def test_a_hand_entry_beats_the_import_on_its_day(self):
        """§5.3: a Health Connect weight is an import, below a check-in on the same day."""
        helpers.write_index(self.home, scenarios.height_only() + [helpers.entry("weight", 97.0, "2026-10-28")])
        self.e.weight(at(28, 21), 95000.0, self.fit)
        self.imported()
        card, _ = helpers.run(self.home, "--units", "metric", "card")
        self.assertEqual(card["body"]["weight"]["you"], "97.0 kg")

    def test_status_and_the_health_view(self):
        self.e.instant("resting_heart_rate_record_table", at(28, 6), 58, self.watch)
        out = self.imported()
        with open(os.path.join(self.home, "status.json")) as f:
            status = json.load(f)
        # the finished status names its zip too, for the status line (round 26)
        done = {"state": "done", "message": "Imported 1 new value", "name": "Health Connect.zip"}
        self.assertEqual((status, out["added"]), (done, 1))
        card, _ = helpers.run(self.home, "card")
        self.assertNotIn("sources", card["health"])  # Records lists imports (D173)
        daily = card["health"]["daily"][0]
        self.assertEqual((daily["mean30"], daily["date"]), ("58 bpm", "Oct 28"))

    def test_the_sample_export_imports(self):
        path = zip_path()
        self.assertEqual(hcf.main([path, "--today", "2026-10-30"]), 0)
        out = self.imported_path(path)
        self.assertEqual(out["skipped"], 0, out)
        got = {e["metric"] for e in entries(self.home) if e["source"] == "health_connect"}
        self.assertEqual(
            got,
            {"weight", "bp_systolic", "bp_diastolic", "resting_hr", "steps", "sleep_total", "vo2max", "height"}
            | {"hrv_rmssd"},
        )

    def imported_path(self, path):
        out, code = run_import(self.home, path)
        self.assertEqual(code, 0, out)
        return out


if __name__ == "__main__":
    unittest.main()
