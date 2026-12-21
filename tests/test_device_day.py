"""Round 37, R33-G-4: on a day two wearables both report resting heart rate or HRV (an Apple Watch through Apple
Health, a WHOOP through its own export), the export added last won the day, so the same record showed another number
after an import order changed. The day now goes to the device with more days of that metric in the record, then by
name, as one export's own days already are (D29); the order the exports were added never decides. Synthetic data."""

import datetime as dt
import unittest

import helpers
from vitruvian import record

TODAY = dt.date(2026, 10, 30)


def days(n):
    return [TODAY - dt.timedelta(days=i) for i in range(n)]


def watch(metric, value, n, at):
    return [
        helpers.entry(
            metric, value, d.isoformat(), source="apple_health", unit="bpm", source_name="Apple Watch", recorded=at
        )
        for d in days(n)
    ]


def whoop(metric, value, at):
    return [
        helpers.entry(metric, value, TODAY.isoformat(), source="whoop", unit="bpm", source_name="WHOOP", recorded=at)
    ]


def today_from(entries, metric="resting_hr"):
    return record.Record(entries, TODAY).daily(metric)[TODAY]["source_name"]


class DeviceDayTest(unittest.TestCase):
    def test_the_device_with_more_days_wins_whatever_came_last(self):
        early, late = "2026-10-30T09:00:00-05:00", "2026-10-30T21:00:00-05:00"
        for metric in ("resting_hr", "hrv_rmssd"):
            self.assertEqual(today_from(watch(metric, 60, 30, early) + whoop(metric, 50, late), metric), "Apple Watch")
            self.assertEqual(today_from(whoop(metric, 50, early) + watch(metric, 60, 30, late), metric), "Apple Watch")

    def test_a_tie_goes_by_mark_never_by_order(self):
        """A tie goes by each device's mark (round 79: the record keeps no name), whichever was added last."""
        early, late = "2026-10-30T09:00:00-05:00", "2026-10-30T21:00:00-05:00"
        a = today_from(watch("resting_hr", 60, 1, early) + whoop("resting_hr", 50, late))
        b = today_from(whoop("resting_hr", 50, early) + watch("resting_hr", 60, 1, late))
        self.assertEqual(a, b)
        self.assertEqual(a, max(("Apple Watch", "WHOOP"), key=helpers.mark))

    def test_a_typed_value_still_beats_every_device(self):
        typed = helpers.entry("resting_hr", 55, TODAY.isoformat(), unit="bpm")
        entries = watch("resting_hr", 60, 30, "2026-10-30T09:00:00-05:00") + [typed]
        self.assertEqual(record.Record(entries, TODAY).daily("resting_hr")[TODAY]["value"], 55)


if __name__ == "__main__":
    unittest.main()
