"""Health Auto Export's Summary, Quick Export's default (round 78): each day's figure read as that day's value, by Apple
Health's own day rules, under keys of its own. Made-up files with the field names of the owner's own default export
(item 102, its structure only) and HealthyApps' published format; never a real export."""

import datetime as dt
import json
import os
import sys
import tempfile
import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_health_auto_export as thae
import test_health_connect as thc
import test_whoop as tw
from vitruvian import store
from vitruvian.record import Record

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

CDT = dt.timezone(dt.timedelta(hours=-5))
VERB = "import-health-auto-export"
TODAY = dt.date(2026, 10, 30)
WATCH = "Test Apple Watch"
MERGED = "Test iPhone|Test Apple Watch"
COARSE = (
    "This file adds up readings by week or month. In Health Auto Export, choose Summary in Quick Export, or Time "
    "Grouping: Days, then export again and add the new file."
)
TOO_BIG = "This file is too big to read. In Health Auto Export, choose Summary (the default) and export again."


def day(n):
    return dt.date(2026, 10, n)


def at(n, hour, minute=0, second=0, tz=CDT):
    return dt.datetime(2026, 10, n, hour, minute, second, tzinfo=tz)


def write(e, made=TODAY, start=None):
    """The file under the name the app gives it, its time the day it was made (the export's own day is partial)."""
    start = start or day(1)
    folder = tempfile.mkdtemp(prefix="hae-", dir=os.environ["VITRUVIAN_HOME"])
    path = e.write(os.path.join(folder, hf.file_name(start, made)))
    stamp = dt.datetime.combine(made, dt.time(9)).timestamp()
    os.utime(path, (stamp, stamp))
    return path


def entries(home, metric=None):
    got, _ = store.Store(home).read_index()
    return [e for e in got if metric is None or e["metric"] == metric]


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


def shown(home, metric, n):
    """The value the record shows for that day."""
    return Record(entries(home), TODAY).daily(metric)[day(n)]["value"]


def sleep_point(e, n):
    return next(p for p in e.metrics["sleep_analysis"]["data"] if p["date"].startswith(day(n).isoformat()))


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.home = home_with_height()

    def test_the_default_quick_export_is_read(self):
        """The owner's default export's shape: steps, resting heart rate and the night, a day's figure each, every
        other metric (heart rate's Min, Avg and Max, energy, walking) passed over."""
        out = imported(self, self.home, write(hf.summary_month(TODAY, tz=CDT), start=day(1)))
        self.assertEqual((out["added"], out.get("held", 0)), (90, 0), out)
        got = entries(self.home)
        mine = [e for e in got if e.get("source") == "health_auto_export"]
        self.assertEqual({e["metric"] for e in mine}, {"steps", "resting_hr", "sleep_total"})
        self.assertTrue(all(e.get("summary") is True for e in mine), mine[:1])
        self.assertTrue(all(e["key"].startswith("hae-day:") for e in mine), mine[:1])
        self.assertEqual(sorted({e["date"][:10] for e in mine if e["metric"] == "steps"})[0], "2026-09-30")

    def test_one_day_by_hand(self):
        """Oct 21: the day's step total, its resting heart rate and the night that ended that morning, its time asleep
        in minutes."""
        e = hf.summary_month(TODAY, tz=CDT)
        imported(self, self.home, write(e))
        self.assertEqual(shown(self.home, "steps", 21), 6400 + 53 * 9)
        self.assertEqual(shown(self.home, "resting_hr", 21), 57 + 9 % 5)
        self.assertAlmostEqual(shown(self.home, "sleep_total", 21), sleep_point(e, 21)["totalSleep"] * 60, places=3)

    def test_every_value_a_summary_can_hold(self):
        """HRV, weight, blood pressure and VO2 max, which the owner's file didn't hold: each a day's figure. Blood
        pressure is the day's average, dated that day (the docs: "Summarized exports use the average of the readings in
        the time group")."""
        e = hf.summary_month(TODAY, tz=CDT, every=True)
        imported(self, self.home, write(e))
        metrics = {x["metric"] for x in entries(self.home) if x.get("source") == "health_auto_export"}
        self.assertTrue({"hrv_sdnn", "weight", "bp_systolic", "bp_diastolic", "vo2max"} <= metrics, metrics)
        bp = sorted((x["date"], x["value"]) for x in entries(self.home, "bp_systolic"))
        first = e.metrics["blood_pressure"]["data"][0]
        self.assertEqual(bp[0], (first["date"].replace(" ", "T", 1)[:19] + "-05:00", float(first["systolic"])))
        self.assertEqual(shown(self.home, "hrv_sdnn", 21), 40 + 9 % 6)

    def test_a_night_counts_on_the_day_its_sleep_ended(self):
        """Apple's rule, "a session counts on the day its last record ends": a summary dated Oct 21 whose sleep ended on
        the morning of Oct 22 is Oct 22's night."""
        e = hf.Export().sleep_summary(day(21), 7.25, at(21, 23, 40), at(22, 7, 5), stages=(0, 4.5, 1.0, 1.75))
        imported(self, self.home, write(e))
        self.assertEqual([(x["date"], x["value"]) for x in entries(self.home, "sleep_total")], [("2026-10-22", 435.0)])

    def test_time_asleep_else_its_stages_else_in_bed(self):
        """totalSleep; without it, the stages added; with no time asleep at all, the time in bed (D140)."""
        e = hf.Export().sleep_summary(day(20), 7.0, at(19, 23), at(20, 6, 30), stages=(0, 4, 1, 2))
        e.sleep_summary(day(21), 0, at(20, 23), at(21, 6, 30), stages=(0.5, 4, 1, 1.5))
        del e.metrics["sleep_analysis"]["data"][-1]["totalSleep"]
        e.sleep_summary(day(22), 0, at(21, 23), at(22, 7), stages=(0, 0, 0, 0), in_bed=8)
        imported(self, self.home, write(e))
        got = sorted((x["date"], x["value"]) for x in entries(self.home, "sleep_total"))
        self.assertEqual(got, [("2026-10-20", 420.0), ("2026-10-21", 420.0), ("2026-10-22", 480.0)])

    def test_sleep_in_minutes(self):
        e = hf.Export().sleep_summary(day(21), 412, at(20, 23), at(21, 6, 52), stages=(0, 300, 52, 60))
        e.metrics["sleep_analysis"]["units"] = "min"
        imported(self, self.home, write(e))
        self.assertEqual([x["value"] for x in entries(self.home, "sleep_total")], [412.0])

    def test_sleep_in_a_unit_it_doesnt_know_is_passed_over(self):
        e = hf.Export().sleep_summary(day(21), 25920, at(20, 23), at(21, 6, 12), stages=(0, 25920, 0, 0))
        e.metrics["sleep_analysis"]["units"] = "s"
        out = imported(self, self.home, write(e))
        self.assertEqual((out["added"], out["reasons"].get("unit s")), (0, 1), out)

    def test_a_night_keeps_the_zone_it_ended_in(self):
        """D452: a night slept away from home says its zone, as Apple's own nights do."""
        tokyo = dt.timezone(dt.timedelta(hours=9))
        e = hf.Export().sleep_summary(day(21), 7.0, at(20, 23, tz=tokyo), at(21, 6, 30, tz=tokyo))
        imported(self, self.home, write(e))
        self.assertEqual([x.get("zone") for x in entries(self.home, "sleep_total")], ["+09:00"])

    def test_a_night_ending_the_day_it_was_made_is_left_out(self):
        e = hf.Export().sleep_summary(day(28), 7.0, at(28, 23), at(29, 6, 30))
        e.sleep_summary(day(29), 6.5, at(29, 23), at(30, 6))
        out = imported(self, self.home, write(e))
        self.assertEqual([x["date"] for x in entries(self.home, "sleep_total")], ["2026-10-29"])
        self.assertEqual(out["reasons"].get("export day"), 1, out)

    def test_the_day_it_was_made_is_left_out(self):
        e = hf.Export().day("step_count", day(29), 7100, CDT).day("step_count", day(30), 900, CDT)
        out = imported(self, self.home, write(e))
        self.assertEqual([x["date"] for x in entries(self.home, "steps")], ["2026-10-29"])
        self.assertEqual(out["reasons"].get("export day"), 1, out)

    def test_adding_the_file_again_adds_nothing(self):
        path = write(hf.summary_month(TODAY, tz=CDT))
        first = imported(self, self.home, path)
        again = imported(self, self.home, path)
        self.assertEqual((again["added"], again["updated"], again["unchanged"]), (0, 0, first["added"]))

    def test_by_the_hour_adds_up_the_day(self):
        """Summarize Data on by hours (Advanced): the day's steps added up, its resting heart rate the hours' mean."""
        e = hf.Export()
        for hour, steps in ((8, 1000), (12, 2000), (17, 3000)):
            e.reading("step_count", at(21, hour), steps, source=MERGED)
        for hour, rest in ((4, 56), (5, 58)):
            e.reading("resting_heart_rate", at(21, hour), rest, source=WATCH)
        imported(self, self.home, write(e))
        self.assertEqual(shown(self.home, "steps", 21), 6000)
        self.assertEqual(shown(self.home, "resting_hr", 21), 57)
        self.assertTrue(all(x.get("summary") for x in entries(self.home) if x.get("source") == "health_auto_export"))

    def test_by_week_or_month_is_refused(self):
        """A week's step total read as a day's would be seven days' steps: refused, with the setting to choose."""
        e = hf.Export()
        for n in (5, 12, 19, 26):
            e.day("step_count", day(n), 52000 + n, CDT, source=MERGED)
            e.day("resting_heart_rate", day(n), 57, CDT, source=WATCH)
        self.assertEqual(refused(self, write(e)), COARSE)

    def test_a_day_with_no_source(self):
        """The app writes `source` only when it has one: a figure without it is read all the same; an HRV no Apple Watch
        is named on waits in Records, as every such HRV does (round 29)."""
        e = hf.Export()
        for n in (20, 21):
            e.day("step_count", day(n), 7000 + n, CDT, source=None)
            e.day("heart_rate_variability", day(n), 44, CDT, source=None, units="ms")
        out = imported(self, self.home, write(e))
        self.assertEqual((out["added"], out["held"]), (2, 2), out)

    def test_unsummarized_files_still_read_under_apples_keys(self):
        """Summarize Data off, as round 77 read it: Apple's own keys, no mark."""
        imported(self, self.home, thae.write(thae.week()))
        mine = [x for x in entries(self.home) if x.get("source") == "health_auto_export"]
        self.assertGreater(len(mine), 40)
        self.assertFalse(any(x.get("summary") or x["key"].startswith("hae-day:") for x in mine), mine[:1])


class OverlapTest(unittest.TestCase):
    """A day another source also brings follows the record's rule for two devices' daily values (record.standing):
    "the one with more days of that metric in the record counts, then by name ... never the export added last". Each
    pair, both ways round. One device's day from its readings and from a summary of them: the readings'."""

    def summary(self, days, value=55, source=MERGED):
        e = hf.Export()
        for n in days:
            e.day("resting_heart_rate", day(n), value, CDT, source=source)
        return write(e), VERB

    def apple(self, days, value=61, source=WATCH):
        e = hf.Export()
        for n in days:
            e.reading("resting_heart_rate", at(n, 15, 2, 41), value, source=source)
        return ah.make_zip(e.apple_lines()), "import-apple-health"

    def detailed(self, days, value=61, source=WATCH):
        e = hf.Export()
        for n in days:
            e.reading("resting_heart_rate", at(n, 15, 2, 41), value, source=source)
        return thae.write(e), VERB

    def connect(self, days, value=61):
        e = thc.hcf.Export()
        watch = e.app("com.example.watch", "Watch")
        for n in days:
            e.instant("resting_heart_rate_record_table", thc.at(n, 6), value, watch)
        return thc.write(e), "import-health-connect"

    def whoop(self, days, value=61):
        e = tw.wf.Export()
        for n in days:
            tw.night(e, n, rhr=value)
        return tw.write(e), "import-whoop"

    def winner(self, files):
        home = home_with_height()
        for path, verb in files:
            imported(self, home, path, verb)
        return shown(home, "resting_hr", 21)

    def both_ways(self, other, expected):
        for files in (other, list(reversed(other))):
            with self.subTest(first=files[0][1]):
                self.assertEqual(self.winner(files), expected)

    def test_each_source_with_more_days_counts(self):
        sources = {"apple": self.apple, "connect": self.connect, "whoop": self.whoop, "detailed": self.detailed}
        for name, make in sources.items():
            with self.subTest(other=name, more="other"):
                self.both_ways([make((20, 21, 22)), self.summary((21,))], 61)
            with self.subTest(other=name, more="summary"):
                self.both_ways([make((21,)), self.summary((18, 19, 20, 21, 22))], 55)

    def test_one_devices_readings_over_its_summary(self):
        """The same watch, read once from its readings and once from the day's summary: the readings' value, whichever
        was added last and however many days each brings."""
        for make in (self.apple, self.detailed):
            with self.subTest(other=make.__name__):
                self.both_ways([make((20, 21, 22)), self.summary((18, 19, 20, 21, 22), source=WATCH)], 61)

    def test_a_summary_never_replaces_a_reading(self):
        home = home_with_height()
        imported(self, home, *self.apple((21,)))
        out = imported(self, home, *self.summary((21,), source=WATCH))
        self.assertEqual((out["added"], out["updated"]), (1, 0), out)
        self.assertEqual([x.get("supersedes") for x in entries(home, "resting_hr")], [None, None])

    def test_blood_pressure_each_instant_once(self):
        """Blood pressure is every reading, each instant once (daily.once_an_instant): the day's average, dated 00:00,
        and the readings it averaged both stand, in either order."""
        readings = hf.Export().pressure(at(21, 7, 30, 44), 131, 84).pressure(at(21, 7, 32, 5), 127, 82)
        average = hf.Export().pressure_day(day(21), 129, 83, CDT)
        files = [(ah.make_zip(readings.apple_lines()), "import-apple-health"), (write(average), VERB)]
        seen = []
        for order in (files, list(reversed(files))):
            home = home_with_height()
            for path, verb in order:
                imported(self, home, path, verb)
            rows = Record(entries(home), TODAY).of("bp_systolic")
            seen.append(sorted((x["date"], x["value"]) for x in rows))
        self.assertEqual(seen[0], seen[1])
        self.assertEqual([v for _d, v in seen[0]], [129.0, 131.0, 127.0])


class MarkerTest(unittest.TestCase):
    """A summarized file's other arrays and unread metrics, each holding a word no reading could: none reaches the
    record, its files or the window."""

    def test_nothing_it_skips_is_kept_or_shown(self):
        home = home_with_height()
        e = thae.with_markers(hf.summary_month(TODAY, tz=CDT, every=True))
        e.metrics["heart_rate"]["data"][0]["note"] = "quoll-rate"
        e.metrics["walking_speed"]["data"][0]["source"] = "bandicoot-shoe"
        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = e.write(os.path.join(downloads, hf.file_name(day(1), TODAY)))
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
        self.assertTrue(any(x.get("summary") for x in entries(home)))
        for where, marker in {**thae.MARKERS, "heart_rate": "quoll-rate", "walking": "bandicoot-shoe"}.items():
            with self.subTest(where=where):
                self.assertNotIn(marker, everything)


class DefinitionsTest(unittest.TestCase):
    def test_blood_pressure_says_a_summary_is_the_days_average(self):
        groups = helpers.run(helpers.new_home(), "card")[0]["reference"]["groups"]
        refs = {r["id"]: r for g in groups for r in g["rows"]}
        for mid in ("bp_systolic", "bp_diastolic"):
            with self.subTest(mid=mid):
                self.assertIn(
                    "Health Auto Export's Summary, its default, holds the day's average instead of each reading: "
                    "Vitruvian keeps that average as one reading that day.",
                    refs[mid]["measure"],
                )


class TooBigTest(unittest.TestCase):
    def test_refused_with_the_setting_to_choose(self):
        """A Detailed Quick Export of a month passes the cap (the owner's 7 days were 123 MB, item 107): refused by its
        size, which a sparse file gives without writing it, before its readings are read."""
        folder = tempfile.mkdtemp(prefix="hae-", dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(folder, hf.file_name(day(1), TODAY))
        with open(path, "wb") as f:
            f.write(b'{"data":{"metrics":[')
        os.truncate(path, 257 * 1024**2)
        self.assertEqual(refused(self, path), TOO_BIG)


if __name__ == "__main__":
    unittest.main()
