"""D514: a Daily row whose newest reading is older than 30 days says why it has no average, in plain
words, where it showed "—". One day alone is never judged (D166), so its last value stays off the row."""

import json
import os
import unittest

import helpers
import scenarios
from helpers import entry
from scenarios import d
from test_coach import HOME_GYM, profile_save
from test_seamless import HAS_SHELL, NEEDS, journey

NO_AVERAGE = "No data in 30 days"


def card_of(rows):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + rows)
    return helpers.run(home, "card")[0]


def daily(card, mid):
    return next(r for r in card["health"]["daily"] if r["id"] == mid)


def old_bp(days_ago):
    return [
        entry("bp_systolic", 124.0, d(days_ago), "apple_health", unit="mmHg"),
        entry("bp_diastolic", 78.0, d(days_ago), "apple_health", unit="mmHg"),
    ]


class TheRowSaysWhyTest(unittest.TestCase):
    def test_a_resting_heart_rate_40_days_old_says_there_is_no_data_in_30_days(self):
        row = daily(card_of([entry("resting_hr", 55.0, d(40), "apple_health")]), "resting_hr")
        self.assertEqual(row["mean30"], NO_AVERAGE)
        # the date is still the newest reading's, so the row says when the data stopped
        self.assertEqual(row["date"], "Sep 20")

    def test_blood_pressure_says_it_too(self):
        self.assertEqual(daily(card_of(old_bp(40)), "bp")["mean30"], NO_AVERAGE)

    def test_a_reading_inside_the_30_days_still_shows_its_average(self):
        row = daily(card_of([entry("resting_hr", 55.0, d(29), "apple_health")]), "resting_hr")
        self.assertEqual(row["mean30"], "55 bpm")

    def test_the_last_value_alone_is_never_shown(self):
        # D166: one day invites the one-day judging D164 ruled out
        row = daily(card_of([entry("resting_hr", 55.0, d(40), "apple_health")]), "resting_hr")
        self.assertNotIn("55", json.dumps(row))

    def test_no_dash_is_left_in_daily(self):
        card = card_of([entry("steps", 9000.0, d(45), unit="count")] + old_bp(31))
        for row in card["health"]["daily"]:
            self.assertNotIn("—", row["mean30"], row["id"])


class TheBriefTest(unittest.TestCase):
    def test_the_brief_has_no_average_and_never_quotes_the_words(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [entry("resting_hr", 55.0, d(40), "apple_health")])
        profile_save(home, HOME_GYM)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            rows = json.load(f)["wearables_30_days"]
        row = next(r for r in rows if r["id"] == "resting_hr")
        self.assertIsNone(row["mean_30_days"])
        self.assertNotIn(NO_AVERAGE, json.dumps(rows))


PAINTED = """
        { wait: "No data in 30 days" },
        function () {
            var words = rig.byText("No data in 30 days", true), date = rig.byText("Sep 20", true);
            var a = words.mapToItem(rig.win.contentItem, 0, 0), b = date.mapToItem(rig.win.contentItem, 0, 0);
            rig.say("apart", a.x + words.contentWidth <= b.x ? "yes" : "no");
            rig.say("whole", words.truncated === true ? "no" : "yes");
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PaintedTest(unittest.TestCase):
    def test_the_words_are_painted_whole_beside_their_date_at_760_px(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [entry("resting_hr", 55.0, d(40), "apple_health")])
        m = journey(home, "health", PAINTED, width=760)
        self.assertEqual((m.get("apart"), m.get("whole")), ("yes", "yes"))


if __name__ == "__main__":
    unittest.main()
