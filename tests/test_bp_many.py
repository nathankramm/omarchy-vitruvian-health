"""Years of blood-pressure readings cost a card no time (round 33, M20). Six years of daily readings (10,950 values)
made every card take 3.9 s, since each reading was matched to its pair by reading every other; a repaint lagged and a
double click came easily. The readings are paired once, and once per card. Every value is synthetic."""

import datetime as dt
import time
import unittest

import helpers
from vitruvian import notes
from vitruvian.record import Record

TODAY = dt.date(2026, 11, 15)


def years_of_readings(days):
    out = []
    for n in range(days):
        stamp = f"{(TODAY - dt.timedelta(days=n)).isoformat()}T07:00:00-06:00"
        out.append(helpers.entry("bp_systolic", 120.0 + n % 9, stamp, "apple_health", "mmHg"))
        out.append(helpers.entry("bp_diastolic", 78.0 + n % 5, stamp, "apple_health", "mmHg"))
    return out


class ManyReadingsTest(unittest.TestCase):
    def test_six_years_pair_in_a_fraction_of_a_second(self):
        record = Record(years_of_readings(6 * 365), TODAY)
        start = time.monotonic()
        readings = notes._readings(record)
        notes.bp_stop(record, TODAY, "us")
        notes.bp_high_note(record, TODAY, "us")
        self.assertLess(time.monotonic() - start, 0.3)
        self.assertEqual(len(readings), 6 * 365)
        self.assertEqual(readings[-1][1:], (120.0, 78.0))


if __name__ == "__main__":
    unittest.main()
