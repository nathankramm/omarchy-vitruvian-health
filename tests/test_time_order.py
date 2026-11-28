"""Two times in different UTC offsets compare by the instant they name, never as text (round 23): the plan was the
live case; the record's same-day winner, the blood-pressure stop line's latest reading and the Records order of
imports compared stamps the same way.

2026-11-01 in Chicago falls back: 01:30 at -05:00 (06:30 UTC) comes before 01:10 at -06:00 (07:10 UTC)."""

import datetime as dt
import unittest

import helpers
from helpers import entry
from vitruvian import changelog, clock, notes
from vitruvian.card import View
from vitruvian.record import Record
from vitruvian.store import Store

DAYLIGHT = "2026-11-01T01:30:00-05:00"
STANDARD = "2026-11-01T01:10:00-06:00"
TODAY = dt.date(2026, 11, 3)


class OrderKeyTest(unittest.TestCase):
    def test_an_instant_orders_by_itself(self):
        self.assertLess(clock.time_order(DAYLIGHT), clock.time_order(STANDARD))
        self.assertGreater(DAYLIGHT, STANDARD, "as text the order is the other way")

    def test_a_date_comes_before_any_time_that_day(self):
        self.assertLess(clock.time_order("2026-11-01"), clock.time_order("2026-11-01T00:30:00+05:00"))

    def test_text_without_an_offset_keeps_its_text(self):
        self.assertEqual(clock.time_order("2026-11-01T01:30:00"), (1, "2026-11-01T01:30:00"))
        self.assertEqual(clock.time_order(""), (0, ""))
        self.assertEqual(clock.time_order(None), (0, ""))


class SameDayWinnerTest(unittest.TestCase):
    def test_the_later_weigh_in_that_day_is_current(self):
        first = entry("weight", 90.0, "2026-11-01", "quick", recorded=DAYLIGHT)
        later = entry("weight", 91.0, "2026-11-01", "quick", recorded=STANDARD)
        for entries in ([first, later], [later, first]):
            with self.subTest(order=[e["value"] for e in entries]):
                self.assertEqual(Record(entries, TODAY).current("weight")["value"], 91.0)

    def test_the_later_reading_that_day_is_current(self):
        first = entry("resting_hr", 60, DAYLIGHT, "apple_health", "bpm")
        later = entry("resting_hr", 55, STANDARD, "apple_health", "bpm")
        self.assertEqual(Record([later, first], TODAY).current("resting_hr")["value"], 55)


class StopLineTest(unittest.TestCase):
    def test_the_stop_line_names_the_latest_reading(self):
        rows = [
            entry("bp_systolic", 185, DAYLIGHT, "apple_health", "mmHg"),
            entry("bp_diastolic", 100, DAYLIGHT, "apple_health", "mmHg"),
            entry("bp_systolic", 190, STANDARD, "apple_health", "mmHg"),
            entry("bp_diastolic", 101, STANDARD, "apple_health", "mmHg"),
        ]
        line = notes.bp_stop(Record(rows, TODAY), TODAY, "us")
        self.assertTrue(line.startswith("Blood pressure 190/101 mmHg on "), line)


class ImportOrderTest(unittest.TestCase):
    def test_the_newest_import_is_listed_first(self):
        rows = [
            entry("steps", 8000, "2026-10-31", "apple_health", "count", recorded=DAYLIGHT, key="a"),
            entry("steps", 8100, "2026-10-31", "health_connect", "count", recorded=STANDARD, key="b"),
        ]
        home = helpers.new_home()
        helpers.write_index(home, rows)
        v = View(Store(home), {}, "us", TODAY, dt.datetime(2026, 11, 3, 12, tzinfo=dt.UTC))
        (imports,) = [g for g in changelog.groups(v) if g["id"] == "imports"]
        self.assertEqual([s["source"] for s in imports["sources"]], ["health_connect", "apple_health"])


if __name__ == "__main__":
    unittest.main()
