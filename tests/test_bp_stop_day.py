"""A blood-pressure line's week counts the days after its reading (round 35, C1-14): 200/130 at 08:00, a 120/80 the
same evening and two more on later days made "3 days", so the stop lifted on readings from two days after it. The days
of the average are the days after the reading's own day; the oracle counts them the same way."""

import datetime as dt
import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
import oracle_vitruvian as oracle
import scenarios
from test_bp_stop_holds import TODAY, bp, helpers_record, home_with, stop_ids
from vitruvian import notes
from vitruvian.record import Record


class TheStopsOwnDayTest(unittest.TestCase):
    def test_a_reading_the_same_day_is_no_day_of_the_week(self):
        home = home_with(bp(8, 200, 130, hour=8), bp(8, 120, 80, hour=20), bp(7, 120, 80), bp(1, 120, 80))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_three_later_days_lift_it(self):
        later = (bp(7, 120, 80), bp(4, 120, 80), bp(1, 120, 80))
        home = home_with(bp(8, 200, 130, hour=8), bp(8, 120, 80, hour=20), *later)
        self.assertEqual(stop_ids(home), [])

    def test_the_high_line_counts_the_same_days(self):
        home = home_with(bp(8, 170, 105, hour=8), bp(8, 120, 80, hour=20), bp(7, 120, 80), bp(1, 120, 80))
        self.assertIsNotNone(notes.bp_high_note(helpers_record(home), TODAY, "us"))


class TheOracleAgreesTest(unittest.TestCase):
    def test_same_day_readings(self):
        cases = [
            [(8, 200, 130, 8), (8, 120, 80, 20), (7, 120, 80, 8), (1, 120, 80, 8)],
            [(8, 200, 130, 8), (8, 120, 80, 20), (7, 120, 80, 8), (4, 120, 80, 8), (1, 120, 80, 8)],
            [(8, 170, 105, 8), (8, 120, 80, 20), (7, 120, 80, 8), (1, 120, 80, 8)],
            [(9, 185, 122, 8), (7, 150, 95, 8), (4, 148, 94, 8), (2, 146, 92, 8)],
        ]
        for case in cases:
            with self.subTest(case=case):
                entries = scenarios.height_only()
                for days_ago, s, dia, hour in case:
                    entries += bp(days_ago, s, dia, hour=hour)
                record = Record(entries, TODAY)
                readings = [(TODAY - dt.timedelta(days=n), s, dia) for n, s, dia, _ in case]
                self.assertEqual(notes.bp_stop(record, TODAY, "us") is not None, oracle.bp_stop(readings, TODAY))
                self.assertEqual(notes.bp_high_note(record, TODAY, "us") is not None, oracle.bp_high(readings, TODAY))


if __name__ == "__main__":
    unittest.main()
