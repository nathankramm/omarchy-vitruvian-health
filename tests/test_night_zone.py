"""A night's date says its time zone when that zone isn't the computer's (round 50, D452; asked on r/whoop on
2026-11-28). Every export dates a night by the morning it ended, in the zone it ended in: WHOOP by its cycle's zone
(its resting heart rate and HRV too), Apple Health and Health Connect by each record's own offset. After a trip Health
showed "Oct 28" for a night that ended on Oct 28 in Tokyo, with nothing to say it was Tokyo's Oct 28. Now it shows
"Oct 28 (UTC+9)", and a night in the computer's own zone shows its date as before, summer time or winter. The suite's
engine runs in America/Chicago (helpers.engine_env). Every value is synthetic."""

import datetime as dt
import os
import sys
import time
import unittest

import helpers
import scenarios
import test_apple_health as ah
import test_health_connect as hc
import test_whoop as tw
from test_layout import RULES
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import night_zone

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import health_connect_fixture as hcf  # noqa: E402
import whoop_fixture as wf  # noqa: E402

CDT = dt.timezone(dt.timedelta(hours=-5))
JST = dt.timezone(dt.timedelta(hours=9))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TOKYO = "Oct 28 (UTC+9)"


class InChicago:
    """The test process in the suite engine's zone, for the rule read in-process."""

    def setUp(self):
        self.was = os.environ.get("TZ")
        os.environ["TZ"] = "America/Chicago"
        time.tzset()

    def tearDown(self):
        if self.was is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self.was
        time.tzset()


class RuleTest(InChicago, unittest.TestCase):
    def away(self, zone, day):
        return night_zone.away({"zone": zone, "date": day})

    def test_a_night_in_the_computers_zone_says_nothing_summer_or_winter(self):
        self.assertEqual(self.away("-05:00", "2026-07-04"), "")
        self.assertEqual(self.away("-06:00", "2026-11-27"), "")

    def test_the_day_the_clocks_change_has_both(self):
        """Nov 1, 2026: Chicago is -05:00 before 2 a.m. and -06:00 after."""
        self.assertEqual(self.away("-05:00", "2026-11-01"), "")
        self.assertEqual(self.away("-06:00", "2026-11-01"), "")
        self.assertEqual(self.away("-05:00", "2026-11-02"), "UTC−5")

    def test_another_zone_is_said_as_a_person_reads_it(self):
        self.assertEqual(self.away("+09:00", "2026-10-28"), "UTC+9")
        self.assertEqual(self.away("+05:30", "2026-10-28"), "UTC+5:30")
        self.assertEqual(self.away("-03:30", "2026-10-28"), "UTC−3:30")
        self.assertEqual(self.away("+00:00", "2026-10-28"), "UTC")
        self.assertEqual(self.away("-06:00", "2026-07-04"), "UTC−6")

    def test_an_entry_with_no_zone_or_a_bad_one_says_nothing(self):
        for zone in (None, "", "+25:00", "+09:60", "UTC+9", "09:00", 9, "+9:00"):
            with self.subTest(zone=zone):
                self.assertEqual(self.away(zone, "2026-10-28"), "")
        self.assertEqual(night_zone.away({"date": "2026-10-28"}), "")
        self.assertEqual(night_zone.away({"zone": "+09:00", "date": "no day"}), "")

    def test_kept_as_an_offset(self):
        self.assertEqual(night_zone.kept(dt.datetime(2026, 10, 28, 6, 45, tzinfo=JST)), "+09:00")
        self.assertEqual(night_zone.kept(dt.datetime(2026, 10, 28, 6, 45, tzinfo=CDT)), "-05:00")
        self.assertEqual(night_zone.kept(dt.datetime(2026, 10, 28, 6, 45, tzinfo=IST)), "+05:30")
        self.assertEqual(night_zone.kept(dt.datetime(2026, 10, 28, 6, 45, tzinfo=dt.UTC)), "+00:00")
        self.assertIsNone(night_zone.kept(dt.datetime(2026, 10, 28, 6, 45)))
        self.assertIsNone(night_zone.kept(None))

    def test_dated(self):
        self.assertEqual(night_zone.dated("Oct 28", {"zone": "+09:00", "date": "2026-10-28"}), TOKYO)
        self.assertEqual(night_zone.dated("Oct 28", {"zone": "-05:00", "date": "2026-10-28"}), "Oct 28")


def daily(home, tz=None):
    """Health's Daily rows by metric: {id: date as shown}."""
    env = {"TZ": tz} if tz else None
    card = helpers.run(home, "card", env=env)[0]
    return {r["id"]: r["date"] for r in card["health"]["daily"]}


def zones(home, metric):
    return {e["date"][:10]: e.get("zone") for e in tw.entries(home, metric)}


def whoop_trip(last_tz=JST):
    e = wf.Export()
    for day in (26, 27):
        tw.night(e, day, rhr=52, hrv=60, asleep=420)
    tw.night(e, 28, rhr=58, hrv=48, asleep=360, tz=last_tz)
    return e


class WhoopTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def imported(self, export):
        out, code = helpers.run(self.home, "import-whoop", tw.write(export))
        self.assertEqual(code, 0, out)
        return out

    def test_a_night_in_tokyo_says_so_on_every_row_it_dates(self):
        """WHOOP dates a cycle's resting heart rate and HRV by its sleep's wake: each says the zone, as Sleep does."""
        self.imported(whoop_trip())
        rows = daily(self.home)
        for metric in ("sleep_total", "resting_hr", "hrv_rmssd"):
            self.assertEqual(rows[metric], TOKYO, metric)
            self.assertEqual(
                zones(self.home, metric), {"2026-10-26": "-05:00", "2026-10-27": "-05:00", "2026-10-28": "+09:00"}
            )

    def test_every_night_at_home_changes_nothing(self):
        self.imported(whoop_trip(last_tz=CDT))
        rows = daily(self.home)
        for metric in ("sleep_total", "resting_hr", "hrv_rmssd"):
            self.assertEqual(rows[metric], "Oct 28", metric)

    def test_a_computer_in_another_zone_says_the_nights(self):
        """Read on a computer set to Tokyo, a night in Chicago is the one in another zone."""
        self.imported(whoop_trip(last_tz=CDT))
        self.assertEqual(daily(self.home, tz="Asia/Tokyo")["sleep_total"], "Oct 28 (UTC−5)")

    def test_a_reimport_adds_nothing(self):
        self.imported(whoop_trip())
        before = len(tw.entries(self.home))
        out = self.imported(whoop_trip())
        self.assertEqual((out["added"], out["updated"]), (0, 0), out)
        self.assertEqual(len(tw.entries(self.home)), before)

    def test_the_copy_for_your_agent_says_it_too(self):
        self.imported(whoop_trip())
        text = helpers.run(self.home, "export-copy")[0]["markdown"]
        sleep = [line for line in text.splitlines() if line.startswith("| Sleep")]
        self.assertEqual(len(sleep), 1, text)
        self.assertIn(TOKYO, sleep[0])


class AppleTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_night_in_tokyo_says_so(self):
        lines = [
            ah.sleep("AsleepCore", "2026-10-26 23:00:00 -0500", "2026-10-27 06:00:00 -0500"),
            ah.sleep("AsleepCore", "2026-10-27 23:00:00 +0900", "2026-10-28 06:00:00 +0900"),
            ah.rec(ah.HK + "RestingHeartRate", 55, "2026-10-28 08:00:00 +0900", unit="count/min"),
        ]
        out, code = ah.run_import(self.home, ah.make_zip(lines))
        self.assertEqual(code, 0, out)
        rows = daily(self.home)
        self.assertEqual(rows["sleep_total"], TOKYO)
        self.assertEqual(zones(self.home, "sleep_total"), {"2026-10-27": "-05:00", "2026-10-28": "+09:00"})
        # a resting heart rate is a day's, not a night's: Apple Health dates it by its own reading
        self.assertEqual(rows["resting_hr"], "Oct 28")
        self.assertEqual(zones(self.home, "resting_hr"), {"2026-10-28": None})

    def test_the_session_that_counts_gives_the_zone(self):
        """A nap ending the same day in another zone is not the night (round 33, A-5), nor is its zone: three hours
        after the night ends, a session of its own."""
        lines = [
            ah.sleep("AsleepCore", "2026-10-27 23:00:00 -0500", "2026-10-28 06:00:00 -0500"),
            ah.sleep("AsleepCore", "2026-10-28 23:00:00 +0900", "2026-10-28 23:40:00 +0900"),
        ]
        ah.run_import(self.home, ah.make_zip(lines))
        self.assertEqual(zones(self.home, "sleep_total"), {"2026-10-28": "-05:00"})
        self.assertEqual(daily(self.home)["sleep_total"], "Oct 28")


class HealthConnectTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())
        self.e = hcf.Export()
        self.fit = self.e.app("com.example.fit", "Fit")

    def test_a_night_in_tokyo_says_so_and_one_at_home_does_not(self):
        self.e.sleep(hc.at(26, 23), hc.at(27, 6), self.fit)
        self.e.sleep(hc.at(27, 23, tz=JST), hc.at(28, 6, tz=JST), self.fit)
        out, code = hc.run_import(self.home, hc.write(self.e))
        self.assertEqual(code, 0, out)
        self.assertEqual(daily(self.home)["sleep_total"], TOKYO)
        self.assertEqual(zones(self.home, "sleep_total"), {"2026-10-27": "-05:00", "2026-10-28": "+09:00"})


class OlderNightsTest(unittest.TestCase):
    def test_a_night_saved_before_zones_were_kept_reads_as_before(self):
        home = helpers.new_home()
        night = helpers.entry("sleep_total", 420.0, "2026-10-28", "whoop")
        helpers.write_index(home, [*scenarios.height_only(), night])
        self.assertEqual(daily(home)["sleep_total"], "Oct 28")


SHOWN = """
    { wait: "Daily" },
    function () {
        rig.say("painted", rig.texts().indexOf("Oct 28 (UTC+9)") >= 0);
        rig.layout("health_zone");
    },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_the_date_and_its_zone_keep_the_layout_rules(self):
        """Health's date column at the narrowest window and a wide one: the zone wraps under its date, never cut."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        helpers.run(home, "import-whoop", tw.write(whoop_trip()))
        for width in (760, 1100):
            m = journey(home, "health", SHOWN, width=width, env={"TZ": "America/Chicago"})
            with self.subTest(width=width):
                self.assertEqual(m.get("painted"), "true", m)
                for rule in RULES:
                    self.assertEqual(m.get(f"layout_health_zone_{rule}"), "0", (rule, m.get("layout_issue")))


if __name__ == "__main__":
    unittest.main()
