"""The blood-pressure stop holds (round 25, review #3): a reading above 180/120 keeps its stop however old it is, and
since round 29 until the readings after it make a 7-day average (tests/test_bp_average.py); the Health row flags it;
and the 30-day average is flagged when it crosses the stop. Before, one 185/122 reading 8 days old gave no stop, no
note and an unflagged "185/122 mmHg"."""

import datetime as dt
import unittest

import helpers
from helpers import entry
from test_coach import HOME_GYM, profile_save, read
from vitruvian import notes

TODAY = dt.date(2026, 10, 30)


def ago(n, hour=8):
    return f"{(TODAY - dt.timedelta(days=n)).isoformat()}T{hour:02d}:00:00-05:00"


def bp(n, s, d, hour=8):
    return [
        entry("bp_systolic", s, ago(n, hour), "apple_health", unit="mmHg"),
        entry("bp_diastolic", d, ago(n, hour), "apple_health", unit="mmHg"),
    ]


def home_with(*readings):
    home = helpers.new_home()
    rows = [entry("height", 180.0, "2026-10-01", "onboarding"), entry("waist", 0.445 * 180 + 8, "2026-10-29")]
    rows += [entry("weight", 95.0, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    for r in readings:
        rows += r
    helpers.write_index(home, rows)
    out, code = helpers.run(home, "details-save", '{"birth_year": "1985"}')
    assert code == 0, out
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    return home


def card(home):
    return helpers.run(home, "card")[0]


def bp_row(home):
    return next(r for r in card(home)["health"]["daily"] if r["id"] == "bp")


def stop_ids(home):
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return [f["id"] for f in read(home, "plan-brief.json")["stop_flags"]]


class TheStopHoldsTest(unittest.TestCase):
    def test_eight_days_old_still_stops(self):
        home = home_with(bp(8, 185, 122))
        self.assertEqual(stop_ids(home), ["blood_pressure"])
        self.assertIn(
            "Blood pressure 185/122 mmHg on Oct 22. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
            card(home)["health"]["notes"],
        )

    def test_a_year_old_reading_still_stops(self):
        home = home_with(bp(365, 150, 125))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_a_week_of_lower_readings_after_it_clears_it(self):
        home = home_with(bp(20, 185, 122), bp(10, 138, 88), bp(6, 136, 86), bp(3, 134, 84))
        self.assertEqual(stop_ids(home), [])
        self.assertNotIn("Seek medical care now.", " ".join(card(home)["health"]["notes"]))

    def test_a_lower_reading_the_same_day_keeps_it(self):
        """Round 29: one lower reading never lifts the stop (round 25 let it)."""
        home = home_with(bp(0, 185, 122, hour=7), bp(0, 150, 95, hour=9))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_a_document_dated_today_stops_over_this_mornings_cuff(self):
        """A document's reading has a day and no time: it counts as the end of its day, so the stop stays."""
        doc = [
            entry("bp_systolic", 185, TODAY.isoformat(), "document", unit="mmHg"),
            entry("bp_diastolic", 122, TODAY.isoformat(), "document", unit="mmHg"),
        ]
        home = home_with(bp(0, 128, 80, hour=7), doc)
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_this_mornings_cuff_stops_beside_a_document_dated_today(self):
        """The other order: which came last is unknown, so a high timed reading on the document's day keeps it too."""
        doc = [
            entry("bp_systolic", 128, TODAY.isoformat(), "document", unit="mmHg"),
            entry("bp_diastolic", 80, TODAY.isoformat(), "document", unit="mmHg"),
        ]
        home = home_with(bp(0, 185, 122, hour=7), doc)
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_a_week_of_cuffs_after_a_document_clears_it(self):
        doc = [
            entry("bp_systolic", 185, (TODAY - dt.timedelta(days=8)).isoformat(), "document", unit="mmHg"),
            entry("bp_diastolic", 122, (TODAY - dt.timedelta(days=8)).isoformat(), "document", unit="mmHg"),
        ]
        home = home_with(doc, bp(7, 128, 80, hour=7), bp(4, 126, 80, hour=7), bp(1, 128, 82, hour=7))
        self.assertEqual(stop_ids(home), [])

    def test_a_cuff_the_day_of_a_document_never_counts_after_it(self):
        """A document's reading is the end of its day: a cuff that morning is before it, never after."""
        doc = [
            entry("bp_systolic", 185, (TODAY - dt.timedelta(days=7)).isoformat(), "document", unit="mmHg"),
            entry("bp_diastolic", 122, (TODAY - dt.timedelta(days=7)).isoformat(), "document", unit="mmHg"),
        ]
        home = home_with(bp(7, 128, 80, hour=7), doc, bp(4, 126, 80, hour=7), bp(0, 128, 82, hour=7))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_a_higher_reading_after_a_lower_one_stops(self):
        home = home_with(bp(20, 130, 80), bp(9, 182, 100))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_exactly_180_120_is_not_above(self):
        self.assertEqual(stop_ids(home_with(bp(2, 180, 120))), [])

    def test_the_line_names_the_latest_stop_reading(self):
        home = home_with(bp(30, 190, 125), bp(10, 186, 121))
        self.assertEqual(
            notes.bp_stop(helpers_record(home), TODAY, "us"),
            "Blood pressure 186/121 mmHg on Oct 20. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
        )


def helpers_record(home):
    from vitruvian import store
    from vitruvian.record import Record

    entries, _ = store.Store(home).read_index()
    return Record(entries, TODAY)


class TheRowFlagsItTest(unittest.TestCase):
    def test_the_row_is_flagged_under_a_stop(self):
        self.assertTrue(bp_row(home_with(bp(8, 185, 122)))["flag"])

    def test_a_calm_row_is_not(self):
        self.assertFalse(bp_row(home_with(bp(8, 128, 82), bp(2, 124, 80)))["flag"])

    def test_the_row_is_flagged_under_a_stop_its_average_is_under(self):
        """Four normal readings bring the 30-day average under the stop; the newest, 185/122, keeps it."""
        row = bp_row(home_with(bp(20, 120, 78), bp(16, 118, 76), bp(12, 122, 80), bp(8, 119, 77), bp(2, 185, 122)))
        self.assertTrue(row["flag"], row)

    def test_the_30_day_average_over_the_stop_is_flagged_without_a_stop(self):
        """Five readings at 190/125, then a week at 175/115: the stop is lifted (round 29), and the average is over."""
        home = home_with(*(bp(n, 190, 125) for n in range(20, 25)), *(bp(n, 175, 115) for n in (19, 17, 12)))
        self.assertEqual(stop_ids(home), [])
        row = bp_row(home)
        self.assertTrue(row["flag"], row)

    def test_every_daily_row_has_a_flag(self):
        rows = card(home_with(bp(8, 128, 82)))["health"]["daily"]
        self.assertTrue(all("flag" in r for r in rows), rows)


if __name__ == "__main__":
    unittest.main()
