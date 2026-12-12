"""D517: the hover card's narrow column never leaves a date's day, or its year, alone on a line ("estimate from your
waist on Dec" over "10", round 65's live pictures), and its weight says it is the 7-day average, as Body's row does."""

import unittest

import helpers
import scenarios
from helpers import entry
from scenarios import INCH, LB, d

NBSP = "\u00a0"


def card_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + entries)
    # as the card is printed: helpers.run reads a no-break space as a space unless asked not to
    return helpers.run(home, "card", raw=True)[0]


def weighed(days):
    return [entry("weight", (214.6 + i / 10) * LB, d(i)) for i in range(days)]


def row(card, label):
    return next(r for r in card["quick"]["rows"] if r["label"] == label)


class DatesKeptTest(unittest.TestCase):
    def test_the_estimates_date_is_one_piece_with_on(self):
        card = card_of(weighed(1) + [entry("waist", 38.0 * INCH, d(3))])
        self.assertEqual(row(card, "Body fat")["note"], f"estimate from your waist on{NBSP}Oct{NBSP}27")

    def test_a_date_of_another_year_keeps_its_year(self):
        card = card_of(weighed(1) + [entry("waist", 38.0 * INCH, "2025-12-10")])
        self.assertEqual(row(card, "Body fat")["note"], f"estimate from your waist on{NBSP}Dec{NBSP}10,{NBSP}2025")

    def test_the_check_in_line_keeps_its_date_whole(self):
        card = card_of(weighed(1) + [entry("waist", 38.0 * INCH, d(3))])
        texts = [line["text"] for line in card["quick"]["lines"]]
        self.assertIn(f"Check-in due{NBSP}Nov{NBSP}10", texts)

    def test_body_and_its_dates_are_as_they_were(self):
        # only the hover's column is narrow: Body's own line keeps its spaces
        card = card_of(weighed(1) + [entry("waist", 38.0 * INCH, d(3))])
        self.assertEqual(card["body"]["headline_source"], "both estimated from your waist on Oct 27 and your weight")


class WeightSaysWhatItIsTest(unittest.TestCase):
    def test_a_full_week_is_the_7_day_average(self):
        self.assertEqual(row(card_of(weighed(7)), "Weight")["note"], "7-day average")

    def test_a_short_week_says_its_days(self):
        self.assertEqual(row(card_of(weighed(3)), "Weight")["note"], f"7-day average (3{NBSP}days)")

    def test_a_single_weigh_in_is_only_itself(self):
        self.assertEqual(row(card_of(weighed(1)), "Weight")["note"], "")

    def test_body_says_the_same(self):
        card = card_of(weighed(3))
        self.assertEqual(card["body"]["weight"]["label"], f"Weight, 7-day average (3{NBSP}days)")


if __name__ == "__main__":
    unittest.main()
