"""Health Auto Export's JSON, read by Vitruvian itself through Apple Health's own rules (round 77, D581): synthetic
files built here in the layout HealthyApps publishes (tools/hae_fixture.py); never a real export."""

import datetime as dt
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
import test_whoop as tw
from vitruvian import store
from vitruvian.record import Record

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

CDT = dt.timezone(dt.timedelta(hours=-5))
VERB = "import-health-auto-export"
TODAY = dt.date(2026, 10, 30)
WATCH = "Test Apple Watch"
VERSION_1 = (
    "This file was exported with Version 1. In Health Auto Export, choose Export Version: Version 2, then export again "
    "and add the new file."
)
NOT_VERSION_2 = (
    "Vitruvian can't read this Health Auto Export file: it isn't in Version 2's format. In Health Auto Export, choose "
    "Export Version: Version 2, then export again and add the new file."
)


def at(day, hour, minute=0, second=0, tz=CDT):
    return dt.datetime(2026, 10, day, hour, minute, second, tzinfo=tz)


def week():
    """Oct 20 to 26: every value Vitruvian reads from Apple Health, as an iPhone and an Apple Watch write them."""
    e = hf.Export()
    for day in range(20, 27):
        e.reading("resting_heart_rate", at(day, 15, 2, 41), 55 + day % 5, source=WATCH)
        e.reading("heart_rate_variability", at(day, 3, 11, 7), 38 + day % 7, source=WATCH)
        e.reading("heart_rate_variability", at(day, 9, 40, 19), 44 + day % 3, source=WATCH)
        e.reading("step_count", at(day, 8, 3, 12), 2400 + day, source="Test iPhone")
        e.reading("step_count", at(day, 17, 41, 55), 3100 + 3 * day, source="Test iPhone")
        e.reading("step_count", at(day, 17, 41, 55), 3000 + 2 * day, source=WATCH)
        onset = at(day - 1, 23, 5, 13)
        e.sleep(onset - dt.timedelta(minutes=12), onset + dt.timedelta(hours=7, minutes=31), "In Bed")
        e.sleep(onset, onset + dt.timedelta(hours=3), "Core")
        e.sleep(onset + dt.timedelta(hours=3), onset + dt.timedelta(hours=3, minutes=20), "Awake")
        e.sleep(onset + dt.timedelta(hours=3, minutes=20), onset + dt.timedelta(hours=4, minutes=30), "Deep")
        e.sleep(onset + dt.timedelta(hours=4, minutes=30), onset + dt.timedelta(hours=7, minutes=22), "REM")
    for day in (20, 23, 26):
        e.reading("weight_body_mass", at(day, 7, 2, 9), 201.4 - day / 10, source="Test Scale")
        e.pressure(at(day, 7, 30, 44), 121 + day % 3, 78 + day % 2)
        e.pressure(at(day, 7, 32, 5), 118 + day % 3, 77 + day % 2)
    e.reading("waist_circumference", at(21, 7, 10, 33), 37.6, source="Health")
    e.reading("vo2_max", at(22, 18, 4, 51), 41.3, source=WATCH, units="ml/(kg·min)")
    e.reading("height", at(20, 9, 1, 2), 70.9, source="Health", units="in")
    return e


def write(e, name="health export.json", made=TODAY, **kw):
    """The file in a folder of its own, its time the day it was made (the export's own day is partial)."""
    folder = tempfile.mkdtemp(prefix="hae-", dir=os.environ["VITRUVIAN_HOME"])
    path = e.write(os.path.join(folder, name), dt.datetime.combine(made, dt.time(9)), **kw)
    stamp = dt.datetime.combine(made, dt.time(9)).timestamp()
    os.utime(path, (stamp, stamp))
    return path


def entries(home, metric=None):
    got, _ = store.Store(home).read_index()
    return [e for e in got if metric is None or e["metric"] == metric]


def readings(home):
    """What the record keeps of each reading, whichever export brought it."""
    keep = ("metric", "date", "value", "unit", "key", "source_name")
    return sorted(tuple(e.get(k) for k in keep) for e in entries(home) if e["metric"] != "height" or e.get("key"))


def home_with_height():
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    return home


def imported(test, home, path, verb=VERB):
    out, code = helpers.run(home, verb, path, check=False)
    test.assertEqual(code, 0, out)
    return out


def refused(test, path):
    home = home_with_height()
    out, code = helpers.run(home, VERB, path, check=False)
    test.assertNotEqual(code, 0, out)
    test.assertEqual([e for e in entries(home) if e.get("source") == "health_auto_export"], [])
    return out.get("error", "")


class RecognizeTest(unittest.TestCase):
    def setUp(self):
        self.home = home_with_height()

    def assert_imported(self, path):
        out, _ = helpers.run(home_with_height(), "add", path)
        self.assertEqual((out.get("kind"), out.get("name")), ("import", "Health Auto Export"), out)
        self.assertEqual(out["command"][-2], VERB)

    def test_add_hands_it_to_its_importer_whatever_its_name(self):
        for name in ("HealthAutoExport.json", "my numbers.json", "renamed.txt"):
            with self.subTest(name=name):
                self.assert_imported(write(week(), name=name))

    def test_pretty_printed_and_with_a_byte_order_mark(self):
        self.assert_imported(write(week(), indent=2))
        path = write(week(), name="bom.json")
        with open(path, "rb") as f:
            body = f.read()
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbf" + body)
        self.assert_imported(path)
        # and read: its values are the file's without the mark
        home = home_with_height()
        out = imported(self, home, path)
        self.assertEqual(out["added"], imported(self, home_with_height(), write(week()))["added"], out)

    def test_in_a_zip_and_in_a_zip_of_other_files(self):
        self.assert_imported(write(week(), name="export.zip", zipped=True, member="health/data.json"))
        outer = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "phone stuff.zip")
        with zipfile.ZipFile(outer, "w") as z:
            z.writestr("nested/data.json", week().text())
            z.writestr("notes.txt", "Bring the cuff on Monday.")
        out, _ = helpers.run(self.home, "add", outer)
        self.assertEqual((out.get("kind"), out.get("name")), ("import", "Health Auto Export"), out)

    def test_in_a_zip_past_the_files_it_looks_at_first(self):
        """A zip whose first eight JSON files are others' is any zip; the app's file in it is still Vitruvian's to read,
        never the agent's."""
        outer = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "phone stuff.zip")
        with zipfile.ZipFile(outer, "w") as z:
            for n in range(8):
                z.writestr(f"settings {n}.json", '{"theme": "dark"}')
            z.writestr("health/data.json", week().text())
        out, _ = helpers.run(self.home, "add", outer)
        self.assertEqual((out.get("kind"), out.get("name")), ("import", "Health Auto Export"), out)
        given = json.loads(out["environment"]["VITRUVIAN_ARGS"])
        done, code = helpers.run(self.home, VERB, *given, check=False)
        self.assertEqual(code, 0, done)
        self.assertGreater(done["added"], 40, done)

    def test_a_route_beside_it_is_named_and_never_sent(self):
        route = b"<?xml version='1.0'?><gpx><trk><name>quokka-route</name></trk></gpx>"
        path = write(week(), name="export.zip", zipped=True, extra=[("Route 1.gpx", route)])
        out, _ = helpers.run(self.home, "add", path)
        self.assertEqual(out.get("name"), "Health Auto Export", out)
        self.assertIn("Route 1.gpx", out.get("text", ""))
        self.assertNotIn("request.json", os.listdir(self.home))

    def test_other_json_is_not_it(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        for name, body in (
            ("list.json", '{"data": [1, 2]}'),
            ("bare.json", '{"metrics": []}'),
            ("later.json", '{"name": "x", "data": {"metrics": []}}'),
        ):
            with self.subTest(name=name):
                path = os.path.join(folder, name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body)
                out, _ = helpers.run(self.home, "add", path, check=False)
                self.assertNotEqual(out.get("kind"), "import", out)
                self.assertFalse(out.get("ok"), out)

    def test_the_drop_asks_to_import_it(self):
        out, _ = helpers.run(self.home, "add-ask", write(week()))
        self.assertEqual((out["kind"], out["button"]), ("import", "Import"), out)
        self.assertIn("Vitruvian reads this export itself", out["details"])


class SameDayTest(unittest.TestCase):
    """One set of readings, as Apple Health's export holds them and as Health Auto Export writes them: the record keeps
    the same values either way, under the same keys, so adding both brings nothing twice."""

    def setUp(self):
        self.e = week()
        self.json_path = write(self.e)
        self.apple_path = ah.make_zip(self.e.apple_lines())

    def test_the_same_numbers_either_way(self):
        apple, hae = home_with_height(), home_with_height()
        imported(self, apple, self.apple_path, "import-apple-health")
        out = imported(self, hae, self.json_path)
        self.assertGreater(out["added"], 40, out)
        self.assertEqual(readings(apple), readings(hae))
        metrics = {e["metric"] for e in entries(hae) if e.get("source") == "health_auto_export"}
        self.assertEqual(
            metrics,
            {
                "resting_hr",
                "hrv_sdnn",
                "steps",
                "sleep_total",
                "weight",
                "bp_systolic",
                "bp_diastolic",
                "waist",
                "vo2max",
            },
        )

    def test_one_day_by_hand(self):
        """Oct 21: the watch's resting heart rate, its HRV's average, the iPhone's steps (the larger total), the night's
        stages less the time awake, and the waist in inches as written."""
        home = home_with_height()
        imported(self, home, self.json_path)
        day = Record(entries(home), TODAY).daily
        self.assertEqual(day("resting_hr")[dt.date(2026, 10, 21)]["value"], 56)
        self.assertEqual(day("hrv_sdnn")[dt.date(2026, 10, 21)]["value"], (38 + 0 + 44 + 0) / 2)
        self.assertEqual(day("steps")[dt.date(2026, 10, 21)]["value"], 2421 + 3163)
        self.assertEqual(day("sleep_total")[dt.date(2026, 10, 21)]["value"], 7 * 60 + 22 - 20)
        waist = entries(home, "waist")[0]
        self.assertEqual((waist["orig"], waist["date"][:10]), ({"value": "37.6", "unit": "in"}, "2026-10-21"))

    def test_both_ways_round_nothing_twice(self):
        for first, second in (
            ((self.apple_path, "import-apple-health"), (self.json_path, VERB)),
            ((self.json_path, VERB), (self.apple_path, "import-apple-health")),
        ):
            with self.subTest(first=first[1]):
                home = home_with_height()
                one = imported(self, home, *first)
                two = imported(self, home, *second)
                self.assertEqual((two["added"], two["updated"]), (0, 0), two)
                self.assertEqual(two["unchanged"], one["added"], two)

    def test_adding_the_file_again_adds_nothing(self):
        home = home_with_height()
        first = imported(self, home, self.json_path)
        again = imported(self, home, self.json_path)
        self.assertEqual((again["added"], again["updated"], again["unchanged"]), (0, 0, first["added"]))
        status = store.Store(home).read_json("status.json")
        self.assertTrue(status["message"].startswith("Nothing new: "), status)
        self.assertTrue(status["message"].endswith("already in your record."), status)

    def test_a_reading_changed_since_is_updated(self):
        """The record's rule for a reading read again (imports.to_entries): a changed value supersedes the old."""
        home = home_with_height()
        imported(self, home, self.apple_path, "import-apple-health")
        e = hf.Export().reading("weight_body_mass", at(23, 7, 2, 9), 199.9, source="Test Scale")
        out = imported(self, home, write(e))
        self.assertEqual((out["added"], out["updated"]), (0, 1), out)
        live = Record(entries(home), TODAY).daily("weight")[dt.date(2026, 10, 23)]
        self.assertEqual((live["source"], live["orig"]["value"]), ("health_auto_export", "199.9"))


class OverlapTest(unittest.TestCase):
    """A day another export also brings: the record's rule for two devices' daily values, the one with more days of
    it in the record, never the export added last (record.standing, round 37, R33-G-4)."""

    def whoop(self, days):
        e = tw.wf.Export()
        for day in days:
            tw.night(e, day, rhr=70)
        return tw.write(e)

    def hae(self, days):
        e = hf.Export()
        for day in days:
            e.reading("resting_heart_rate", at(day, 15, 2, 41), 52, source=WATCH)
        return write(e)

    def winner(self, paths):
        home = home_with_height()
        for path, verb in paths:
            imported(self, home, path, verb)
        return Record(entries(home), TODAY).daily("resting_hr")[dt.date(2026, 10, 21)]["value"]

    def test_both_ways_round(self):
        for whoop_days, hae_days, expected in (((20, 21, 22), (21,), 70), ((21,), (18, 19, 20, 21, 22), 52)):
            whoop, hae = self.whoop(whoop_days), self.hae(hae_days)
            for order in (((whoop, "import-whoop"), (hae, VERB)), ((hae, VERB), (whoop, "import-whoop"))):
                with self.subTest(whoop=whoop_days, first=order[0][1]):
                    self.assertEqual(self.winner(order), expected)


class RefusedTest(unittest.TestCase):
    """A summarized file is read since round 78 (tests/test_hae_summary.py); one reading on the hour is still a
    reading, under Apple's keys."""

    def test_one_reading_on_the_hour_is_a_reading(self):
        e = hf.Export().reading("weight_body_mass", at(21, 7), 200.2, source="Health")
        home = home_with_height()
        out = imported(self, home, write(e))
        self.assertEqual(out["added"], 1, out)
        self.assertFalse(any(x.get("summary") for x in entries(home)))

    def test_heights_entered_on_the_hour_are_read(self):
        """A height typed into Health twice, each on a whole hour, is the person's own entry: never a summary's sign, so
        the file's other readings stay readings."""
        e = hf.Export().reading("weight_body_mass", at(21, 7, 31), 200.2, source="Health")
        for day in (20, 26):
            e.reading("height", at(day, 9), 70.9, source="Health", units="in")
        home = home_with_height()
        out = imported(self, home, write(e))
        self.assertNotIn("error", out)
        self.assertFalse(any(x.get("summary") for x in entries(home)), entries(home))

    def test_version_1(self):
        e = week().workout(name="Running", start="2026-10-21 07:00:00 -0500", end="2026-10-21 07:30:00 -0500")
        e.workouts[0]["activeEnergy"] = {"qty": 350, "units": "kcal"}
        self.assertEqual(refused(self, write(e)), VERSION_1)

    def test_version_2_workouts_are_passed_over(self):
        e = week().workout(
            id="550e8400-e29b-41d4-a716-446655440000",
            name="Running",
            start="2026-10-21 07:00:00 -0500",
            end="2026-10-21 07:30:00 -0500",
            duration=1800,
            route=[{"latitude": 37.7749, "longitude": -122.4194, "timestamp": "2026-10-21 07:00:00 -0500"}],
        )
        out = imported(self, home_with_height(), write(e))
        self.assertGreater(out["added"], 40, out)

    def test_a_later_version(self):
        for where in ("top", "data"):
            with self.subTest(where=where):
                e = week()
                if where == "top":
                    e.top["version"] = 3
                else:
                    e.others["version"] = 3
                self.assertEqual(refused(self, write(e)), NOT_VERSION_2)

    def test_readings_in_another_shape(self):
        e = hf.Export().raw("resting_heart_rate", "count/min", [{"value": 55, "time": "2026-10-21T15:02:41Z"}] * 3)
        self.assertEqual(refused(self, write(e)), NOT_VERSION_2)

    def test_not_json_after_its_first_bytes(self):
        path = write(week())
        with open(path, "ab") as f:
            f.write(b"}}garbage")
        self.assertEqual(refused(self, path), NOT_VERSION_2)

    def test_too_large(self):
        try:
            from vitruvian import health_auto_export as hae
        except ImportError:
            self.fail("no health_auto_export module")
        path = write(week())
        kept = hae.MAX_BYTES
        hae.MAX_BYTES = 1000
        try:
            with self.assertRaises(hae.Refused) as caught:
                hae.parse(path)
        finally:
            hae.MAX_BYTES = kept
        self.assertEqual(
            str(caught.exception),
            "This file is too big to read. In Health Auto Export, choose Summary (the default) and export again.",
        )

    def test_too_large_is_said_before_a_byte_is_read(self):
        """A file past the cap is refused by its size: 256 MB is never read into memory only to say no."""
        try:
            from vitruvian import health_auto_export as hae
        except ImportError:
            self.fail("no health_auto_export module")
        path = write(week())
        opened = []

        def opening(*args, **kw):
            opened.append(args[0])
            return open(*args, **kw)

        kept = hae.MAX_BYTES
        hae.MAX_BYTES = 1000
        hae.open = opening
        try:
            with self.assertRaises(hae.Refused):
                hae.parse(path)
        finally:
            hae.MAX_BYTES = kept
            del hae.open
        self.assertEqual(opened, [])

    def test_a_damaged_zip_says_export_it_again(self):
        path = write(week(), name="export.zip", zipped=True)
        with open(path, "r+b") as f:
            f.truncate(os.path.getsize(path) - 30)
        home = home_with_height()
        out, _ = helpers.run(home, VERB, path, check=False)
        self.assertFalse(out.get("ok"), out)
        self.assertIn("Export a Health Auto Export file (JSON) again", out.get("error", ""), out)


class ReadTest(unittest.TestCase):
    def setUp(self):
        self.home = home_with_height()

    def test_new_optional_fields_are_ignored(self):
        e = week()
        for metric in e.metrics.values():
            metric["aggregation"] = "none"
            for point in metric["data"]:
                point["confidence"] = {"level": [1, 2, {"deep": True}]}
        e.others["exportedBy"] = {"app": "x", "list": [[], {}]}
        e.top["generated"] = "2026-10-30T09:00:00Z"
        apple = home_with_height()
        imported(self, apple, ah.make_zip(week().apple_lines()), "import-apple-health")
        imported(self, self.home, write(e))
        self.assertEqual(readings(self.home), readings(apple))

    def test_hrv_no_apple_watch_wrote_waits_in_review(self):
        e = hf.Export().reading("heart_rate_variability", at(21, 3, 11, 7), 48, source="Test Ring")
        out = imported(self, self.home, write(e))
        self.assertEqual((out["added"], out["held"]), (0, 1), out)

    def test_the_day_it_was_made_is_left_out(self):
        e = hf.Export()
        e.reading("step_count", at(29, 10, 4, 1), 4000)
        e.reading("step_count", at(30, 8, 4, 1), 900)
        out = imported(self, self.home, write(e, made=dt.date(2026, 10, 30)))
        self.assertEqual([x["date"] for x in entries(self.home, "steps")], ["2026-10-29"])
        self.assertEqual(out["reasons"].get("export day"), 1, out)

    def test_a_unit_it_doesnt_know_is_skipped_and_said(self):
        e = hf.Export().reading("weight_body_mass", at(21, 7, 2, 9), 14.2, units="st", source="Test Scale")
        e.reading("weight_body_mass", at(22, 7, 2, 9), 14.1, units="st", source="Test Scale")
        imported(self, self.home, write(e))
        status = store.Store(self.home).read_json("status.json")
        self.assertIn("skipped (unit st)", status["message"])

    def test_vo2_max_in_each_spelling_of_its_unit(self):
        """HealthKit's one unit for VO₂ max, however the app spells it: two of these the dictionary alone refuses."""
        spellings = ("ml/(kg·min)", "ml/kg·min", "ml/min·kg", "ml/kg/min", "ml/min/kg", "mL/(kg*min)")
        for day, units in enumerate(spellings, start=20):
            e = hf.Export().reading("vo2_max", at(day, 18, 4, 51), 41.3, source=WATCH, units=units)
            imported(self, self.home, write(e))
        got = sorted((x["date"][:10], x["value"]) for x in entries(self.home, "vo2max"))
        self.assertEqual(got, [(f"2026-10-{day}", 41.3) for day in range(20, 26)])

    def test_a_metric_whose_name_isnt_text_is_passed_over(self):
        """Round 77's own run: a list for a name ended the read on Python's own error, not a line of Vitruvian's."""
        e = week().raw("odd", "lb", [{"qty": 150, "date": "2026-10-21 07:02:09 -0500", "source": "Test Scale"}])
        e.metrics["odd"]["name"] = ["weight_body_mass"]
        out = imported(self, self.home, write(e))
        self.assertEqual(out["added"], imported(self, home_with_height(), write(week()))["added"], out)
        self.assertNotIn(150.0, [x["value"] for x in entries(self.home) if x["metric"] == "weight"])

    def test_metrics_it_doesnt_read_are_never_kept(self):
        e = week().raw("body_fat_percentage", "%", [{"qty": 21.5, "date": "2026-10-21 07:02:09 -0500"}])
        e.raw("heart_rate", "count/min", [{"date": "2026-10-21 07:02:09 -0500", "Min": 50, "Avg": 60, "Max": 70}])
        imported(self, self.home, write(e))
        self.assertNotIn("body_fat_pct", {x["metric"] for x in entries(self.home)})


MARKERS = {
    "stateOfMind": "quokka-mood",
    "medications": "wombat-pill",
    "symptoms": "numbat-ache",
    "cycleTracking": "bilby-cycle",
    "ecg": "dingo-voltage",
    "heartRateNotifications": "echidna-alert",
    "workouts": "platypus-route",
    "metrics": "kookaburra-food",
    "beat": "wallaby-beat",
}


def with_markers(e=None):
    """Every array the app writes, each holding a word no reading could: none may reach the record, a log or the
    window. On the week's readings, or on `e`, which brings an HRV."""
    e = week() if e is None else e
    e.array("stateOfMind", [{"id": "1", "start": "2026-10-21T22:00:00Z", "labels": [MARKERS["stateOfMind"]]}])
    e.array("medications", [{"displayText": MARKERS["medications"], "dosage": 1, "start": "2026-10-21 08:00:00 -0500"}])
    e.array("symptoms", [{"name": MARKERS["symptoms"], "start": "2026-10-21 08:00:00 -0500", "severity": "Mild"}])
    e.array("cycleTracking", [{"name": MARKERS["cycleTracking"], "date": "2026-10-21 00:00:00 -0500"}])
    voltages = [{"date": 1761058800.5, "voltage": 1}]
    e.array("ecg", [{"classification": MARKERS["ecg"], "voltageMeasurements": voltages}])
    e.array(
        "heartRateNotifications", [{"kind": MARKERS["heartRateNotifications"], "heartRate": [{"date": 1761058800}]}]
    )
    e.workout(
        id="w1",
        name=MARKERS["workouts"],
        start="2026-10-21 07:00:00 -0500",
        end="2026-10-21 07:30:00 -0500",
        duration=1800,
        route=[{"latitude": -35.1, "longitude": 149.1, "timestamp": MARKERS["workouts"]}],
    )
    e.raw("dietary_energy", "kcal", [{"qty": 240, "date": "2026-10-21 08:00:00 -0500", "foodType": MARKERS["metrics"]}])
    beats = [{"timestamp": 1761058800.1, "note": MARKERS["beat"]}]
    e.metrics["heart_rate_variability"]["data"][0]["heartbeats"] = beats
    return e


class MarkerTest(unittest.TestCase):
    def test_nothing_of_the_arrays_it_skips_is_kept_or_shown(self):
        home = home_with_height()
        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = with_markers().write(os.path.join(downloads, "health export.json"))
        os.utime(path, (dt.datetime(2026, 10, 30, 9).timestamp(),) * 2)
        env = {"VITRUVIAN_DOWNLOADS": downloads}
        out, _ = helpers.run(home, "add", path, env=env)
        self.assertEqual(out.get("name"), "Health Auto Export", out)
        imported(self, home, path)
        said = [json.dumps(out)]
        for verb in (["card"], ["recent-docs"], ["ask-brief"], ["plan-brief"]):
            got, _ = helpers.run(home, *verb, env=env, check=False)
            said.append(json.dumps(got, ensure_ascii=False))
        for root, _dirs, files in os.walk(home):
            for name in files:
                with open(os.path.join(root, name), "rb") as f:
                    said.append(f.read().decode("utf-8", "replace"))
        everything = "\n".join(said)
        self.assertIn("Health Auto Export", everything)
        for where, marker in MARKERS.items():
            with self.subTest(where=where):
                self.assertNotIn(marker, everything)

    def test_a_reading_shaped_as_a_metric_elsewhere_is_never_read(self):
        """Only `metrics` is read as metrics: the same shape in any other array, or one added later, is passed over."""
        weighed = {"qty": 123.4, "date": "2026-10-21 07:02:09 -0500", "source": "Test Scale"}
        shaped = {"name": "weight_body_mass", "units": "lb", "data": [weighed]}
        others = ("stateOfMind", "medications", "symptoms", "cycleTracking", "ecg", "heartRateNotifications", "new")
        for where in others:
            with self.subTest(where=where):
                home = home_with_height()
                imported(self, home, write(week().array(where, [shaped])))
                self.assertNotIn("2026-10-21", [x["date"][:10] for x in entries(home, "weight")])


class RecordsTest(unittest.TestCase):
    def test_records_names_the_import_and_its_values(self):
        home = home_with_height()
        out = imported(self, home, write(week()))
        card, _ = helpers.run(home, "card")
        imports = next(g for g in card["records"]["groups"] if g["id"] == "imports")
        source = next(s for s in imports["sources"] if s["source"] == "health_auto_export")
        self.assertEqual(source["text"], "Health Auto Export · last import Oct 30")
        self.assertEqual(source["runs"][0]["what"], f"{out['added']} values")
        self.assertEqual(source["runs"][0]["name"], "health export.json")

    def test_the_add_list_lists_it_and_says_when_it_was_added(self):
        home = home_with_height()
        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = week().write(os.path.join(downloads, "health export.json"))
        with open(os.path.join(downloads, "notes.json"), "w", encoding="utf-8") as f:
            f.write('{"todo": ["call the gym"]}')
        env = {"VITRUVIAN_DOWNLOADS": downloads}
        before, _ = helpers.run(home, "recent-docs", env=env)
        self.assertEqual([(d["name"], d["added"]) for d in before["docs"]], [("health export.json", "")])
        self.assertIn("notes.json", [d["name"] for d in before["others"]])
        imported(self, home, path)
        after, _ = helpers.run(home, "recent-docs", env=env)
        self.assertEqual([(d["name"], d["added"]) for d in after["docs"]], [("health export.json", "Added Oct 30")])

    def test_definitions_name_it_where_it_brings_a_value(self):
        groups = helpers.run(helpers.new_home(), "card")[0]["reference"]["groups"]
        refs = {r["id"]: r for g in groups for r in g["rows"]}
        for mid in ("resting_hr", "hrv_sdnn", "steps", "sleep_total", "weight", "waist", "vo2max", "bp_systolic"):
            self.assertIn("Health Auto Export", refs[mid]["comes_from"], mid)
        for mid in ("hrv_rmssd", "body_fat_pct", "ldl_c"):
            self.assertNotIn("Health Auto Export", refs[mid]["comes_from"], mid)

    def test_add_a_document_gives_its_steps(self):
        card, _ = helpers.run(helpers.new_home(), "card")
        rows = {r["title"]: r["steps"] for r in card["onboarding"]["add_exports"]}
        steps = rows.get("iPhone: Health Auto Export (JSON)")
        self.assertIsNotNone(steps, list(rows))
        self.assertIn("Quick Export, as it opens, is the one to use: JSON, Version 2, Summary.", steps[1])
        self.assertIn("Only for several blood pressure readings a day, use Advanced instead", steps[2])
        self.assertEqual(steps[-1], "Drop the JSON file on this window, or Add it from the list below.")


class WalkTest(unittest.TestCase):
    """Where a value ends, found without decoding it, is where JSON's own reader ends it."""

    def test_against_jsons_own_reader(self):
        try:
            from vitruvian import health_auto_export as hae
        except ImportError:
            self.fail("no health_auto_export module")
        rng = random.Random(77)

        def value(depth):
            kind = rng.randrange(7 if depth < 4 else 4)
            if kind == 0:
                return rng.choice([True, False, None, 0, -1.5e-3, 12345678901234567890])
            if kind == 1:
                return "".join(rng.choice('ab"\\/\n\u00e9\u2019{}[],:') for _ in range(rng.randrange(8)))
            if kind == 2:
                return rng.uniform(-1e6, 1e6)
            if kind == 3:
                return rng.randrange(-1000, 1000)
            if kind in (4, 5):
                return [value(depth + 1) for _ in range(rng.randrange(4))]
            return {str(value(depth + 1)): value(depth + 1) for _ in range(rng.randrange(4))}

        for n in range(400):
            doc = value(0)
            text = json.dumps(doc, indent=rng.choice([None, 1]), ensure_ascii=rng.random() < 0.5)
            data = text.encode("utf-8") + b"  ,tail"
            with self.subTest(n=n):
                end = hae.value_end(data, 0)
                self.assertEqual(json.loads(data[:end]), doc)
                self.assertEqual(data[end:].strip(), b",tail")


class FixtureTest(unittest.TestCase):
    """The file tools/every-view.sh drops, made by the fixture's command line, as the app writes it."""

    def offsets(self, today):
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "health-data.json")
        tool = os.path.join(helpers.REPO, "tools", "hae_fixture.py")
        env = dict(os.environ, TZ="America/Chicago")
        subprocess.run([sys.executable, "-B", tool, path, "--today", today], env=env, check=True, capture_output=True)
        with open(path, encoding="utf-8") as f:
            metrics = json.load(f)["data"]["metrics"]
        stamps = [p[k] for m in metrics for p in m["data"] for k in ("date", "start", "end") if k in p]
        return {stamp[-5:] for stamp in stamps}, {m["name"] for m in metrics}

    def test_each_time_in_the_computers_own_zone_that_day(self):
        """A fixed UTC-5 put "(UTC-5)" after every night in the pictures, taken in Chicago in December (round 77)."""
        self.assertEqual(self.offsets("2026-12-19")[0], {"-0600"})
        self.assertEqual(self.offsets("2026-07-15")[0], {"-0500"})

    def test_it_brings_every_value_vitruvian_reads_but_height(self):
        """Height comes from Your details in the pictures; VO2 max was missing from them until round 77's look."""
        self.assertEqual(self.offsets("2026-12-19")[1], set(hf.DEFAULT_UNITS) - {"height"})

    def test_version_1_is_the_file_refused(self):
        """Round 78: the every-view pictures' refused file, a Summary whose workouts have no id or duration."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(folder, "HealthAutoExport-2026-11-19-2026-12-18.json")
        tool = os.path.join(helpers.REPO, "tools", "hae_fixture.py")
        argv = [sys.executable, "-B", tool, path, "--today", "2026-12-19", "--summary", "--version1"]
        subprocess.run(argv, check=True, capture_output=True)
        with open(path, encoding="utf-8") as f:
            workouts = json.load(f)["data"]["workouts"]
        self.assertEqual([sorted(w) for w in workouts], [["end", "name", "start"]] * 2)
        home = helpers.new_home()
        out, code = helpers.run(home, "import-health-auto-export", path, check=False)
        self.assertEqual((code, out.get("error")), (1, VERSION_1), out)


if __name__ == "__main__":
    unittest.main()
