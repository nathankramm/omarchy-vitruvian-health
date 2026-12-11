"""A months-old waist never drives the numbers silently (round 29, review #25, the small version): the estimate and
everything from it carry the waist's date, and "Check-in due" follows the waist's own 14-day window, whatever other
site was measured since."""

import datetime as dt
import unittest

import helpers
from helpers import entry
from test_coach import HOME_GYM, profile_save

TODAY = "2026-11-13"
WAIST_DAY = "2026-05-03"
FROM_WAIST = "from your waist on May 3"


def day(n_ago):
    return (dt.date.fromisoformat(TODAY) - dt.timedelta(days=n_ago)).isoformat()


def home_of(rows):
    home = helpers.new_home()
    helpers.write_index(home, [entry("height", 180.0, "2026-04-01", "onboarding"), *rows])
    return home


def the_review_case():
    """Waist 95 cm on May 3, weigh-ins down to 85 kg, then a check-in of the chest only on Nov 10."""
    rows = [entry("weight", 95.0, WAIST_DAY, "quick"), entry("waist", 95.0, WAIST_DAY)]
    rows += [entry("weight", 85.0, day(n), "quick") for n in range(7)]
    rows.append(entry("chest", 104.0, "2026-11-10"))
    return home_of(rows)


def card_of(home):
    out, code = helpers.run(home, "card", today=TODAY)
    assert code == 0, out
    return out


class TheEstimateIsDatedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = the_review_case()
        cls.card = card_of(cls.home)
        cls.body = cls.card["body"]

    def test_the_estimate_is_from_the_waist(self):
        self.assertEqual(self.body["body_fat"]["kind"], "estimate")

    def test_the_headlines_say_the_waists_date(self):
        self.assertIn(FROM_WAIST, self.body["headline_source"])

    def test_the_hover_says_the_waists_date(self):
        row = next(r for r in self.card["quick"]["rows"] if r["label"] == "Body fat")
        self.assertIn(FROM_WAIST, row["note"])

    def test_the_export_says_the_waists_date(self):
        text = helpers.run(self.home, "export-copy", today=TODAY)[0]["markdown"]
        self.assertIn(f"| Body fat (estimate {FROM_WAIST}) |", text)


class CheckInDueFollowsTheWaistTest(unittest.TestCase):
    def test_a_chest_since_does_not_reset_the_waists_window(self):
        status = card_of(the_review_case())["body"]["tape_status"]
        self.assertTrue(status["due"])
        self.assertEqual(status["text"], "Last check-in Nov 10 · Overdue since May 17")

    def test_a_skipped_waist_still_names_its_day(self):
        """A check-in 3 days ago that skipped the waist never hides a six-month-old waist (R27-#25's gate part; round 37
        supersedes D178's exemption): the line under Make a plan names its day, and the plan runs on it (round 63)."""
        home = the_review_case()
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        coach = helpers.run(home, "card", today=TODAY)[0]["plan"]["coach"]
        self.assertTrue(coach["nudges"], coach)
        self.assertEqual(coach["nudges"][0]["text"], "Your waist is from May 3. A check-in would sharpen this plan")
        out, code = helpers.run(home, "coach", today=TODAY, check=False)
        self.assertEqual(code, 0, out)

    def test_a_current_waist_after_a_skipped_one_plans(self):
        """The gate reads the waist's own age: a waist 20 days old, under its 28-day limit, plans."""
        rows = [entry("weight", 85.0, day(n), "quick") for n in range(7)]
        rows += [entry("waist", 92.0, day(20)), entry("chest", 104.0, day(3))]
        home = home_of(rows)
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach", today=TODAY, check=False)
        self.assertEqual(code, 0, out)

    def test_a_current_waist_sets_the_next_date(self):
        rows = [entry("weight", 85.0, day(n), "quick") for n in range(7)]
        rows += [entry("waist", 92.0, day(3)), entry("chest", 104.0, day(1))]
        status = card_of(home_of(rows))["body"]["tape_status"]
        self.assertFalse(status["due"])
        self.assertEqual(status["text"], "Last check-in Nov 12 · Due Nov 24")

    def test_no_waist_yet_is_due_today(self):
        rows = [entry("weight", 85.0, day(1), "quick"), entry("chest", 104.0, day(1))]
        status = card_of(home_of(rows))["body"]["tape_status"]
        self.assertTrue(status["due"])
        self.assertEqual(status["text"], "Last check-in Nov 12 · Due today")


if __name__ == "__main__":
    unittest.main()
