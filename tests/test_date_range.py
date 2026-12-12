"""D516: a document whose values are from many days names their range on its Records line, "From May 2 to Oct 14,
166 days", where "Also from Oct 13, Oct 12, Oct 11 and 162 more days" named three days and counted the rest (round
65's live pictures). Up to four days, each is still named (round 64)."""

import datetime as dt
import unittest

from test_date_order import line_of, read_days
from test_records_changelog import card_of, groups, lab

NEWEST = dt.date(2026, 10, 14)


def nights(count, newest=NEWEST):
    """A WHOOP sleeps.csv added as a document: one value a night for `count` nights up to `newest`."""
    rows = []
    for i in range(count):
        e = lab("sleep_total", 420, 0, "P1", sha="1" * 64, name="sleeps.csv", unit="min")
        e["date"] = (newest - dt.timedelta(days=i)).isoformat()
        rows.append(e)
    return rows


def days_of(entries):
    _, card = card_of(entries)
    return groups(card)["other"]["lines"][0]["days"]


class RangeTest(unittest.TestCase):
    def test_166_nights_read_as_their_range(self):
        self.assertEqual(days_of(nights(166)), "From May 2 to Oct 14, 166 days")

    def test_five_days_read_as_their_range(self):
        home, rid = read_days(["2026-10-14", "2026-09-01", "2026-08-01", "2026-07-01", "2026-06-01"])
        self.assertEqual(line_of(home, rid)["days"], "From Jun 1 to Oct 14, 5 days")

    def test_four_days_are_each_still_named(self):
        home, rid = read_days(["2026-10-14", "2026-09-01", "2026-08-01", "2026-07-01"])
        self.assertEqual(line_of(home, rid)["days"], "Also from Sep 1, Aug 1 and Jul 1")

    def test_the_count_is_of_days_with_values_not_of_the_calendar(self):
        # two nights a week apart, five times: 5 days, though the range spans 29
        rows = nights(1) + [e for k in range(1, 5) for e in nights(1, NEWEST - dt.timedelta(days=7 * k))]
        self.assertEqual(days_of(rows), "From Sep 16 to Oct 14, 5 days")

    def test_a_far_older_day_shows_as_the_range_start_with_its_year(self):
        # a day read a year off still shows, as the range's first day (round 64: every saved value's date shows)
        rows = nights(4) + nights(1, dt.date(2025, 12, 20))
        self.assertEqual(days_of(rows), "From Dec 20, 2025 to Oct 14, 5 days")


if __name__ == "__main__":
    unittest.main()
