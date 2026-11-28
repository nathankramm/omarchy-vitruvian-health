"""An import never brings a date the record can't hold (round 33, M12). An Apple export with a weight dated
0001-01-01 imported ("added 2"), then every card and Remove failed ("Restarting won't fix it") and only Delete
everything from a terminal helped: year 1 at a negative offset has no instant. A value dated before 1900 or after
today is skipped and counted, and ordering by time never fails on one already kept."""

import datetime as dt
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import clock, imports

NOW = dt.datetime(2026, 11, 15, 9, 30, tzinfo=dt.timezone(dt.timedelta(hours=-6)))


def cand(date):
    return (f"apple:weight:{date}", "weight", date, 80.0, 80.0, "kg", "Scale")


class BoundsTest(unittest.TestCase):
    def test_a_date_out_of_range_is_skipped(self):
        for date in ("0001-01-01T00:00:00-07:00", "1899-12-31T08:00:00-07:00", "2027-02-01T08:00:00-06:00"):
            with self.subTest(date=date):
                stats = imports.Stats()
                self.assertEqual(imports.to_entries([cand(date)], {}, NOW, stats, "apple_health"), [])
                self.assertEqual(stats.reasons, {imports.DATE_OUT_OF_RANGE: 1})

    def test_a_date_in_range_is_kept(self):
        stats = imports.Stats()
        got = imports.to_entries([cand("2026-11-14T08:00:00-06:00")], {}, NOW, stats, "apple_health")
        self.assertEqual(len(got), 1)

    def test_ordering_never_fails_on_year_one(self):
        for stamp in ("0001-01-01T00:00:00-07:00", "0001-01-01T00:00:00+05:00", "9999-12-31T23:00:00-05:00"):
            with self.subTest(stamp=stamp):
                self.assertEqual(clock.time_order(stamp)[0], 1)


if __name__ == "__main__":
    unittest.main()
