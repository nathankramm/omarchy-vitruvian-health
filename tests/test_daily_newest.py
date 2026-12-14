"""The Health tab's Daily section says how new its data is when none of it is from the last 30 days (round 72, D552;
the owner's words): "Newest data is from Nov 11. · Add ›" under the Daily heading, its link opening Add a document.
Nothing when any Daily row has a reading in 30 days, and nothing when there is no daily data at all (the empty
state stays)."""

import unittest

import helpers
import scenarios
from scenarios import d
from test_seamless import HAS_SHELL, NEEDS, journey

# the window's dates, written here, not read from the code under test (helpers.run pins Oct 30, 2026)
SAID = {d(40): "Sep 20", d(45): "Sep 15", d(31): "Sep 29", d(400): "Sep 25, 2025"}


def apple(metric, value, day):
    return helpers.entry(metric, value, day + "T07:00:00-05:00", "apple_health", key=f"{metric}|{day}")


def home_with(entries):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + entries)
    return home


def health(home):
    out, code = helpers.run(home, "card")
    assert code == 0, out
    return out["health"]


class NewestTest(unittest.TestCase):
    def test_every_row_past_30_days_says_the_newest_day(self):
        h = health(home_with([apple("resting_hr", 58, d(45)), apple("steps", 8000, d(40))]))
        self.assertEqual(h.get("daily_newest"), {"text": f"Newest data is from {SAID[d(40)]}.", "link": "Add ›"})

    def test_blood_pressure_counts_among_the_rows(self):
        old = [apple("resting_hr", 58, d(45)), apple("bp_systolic", 118, d(31)), apple("bp_diastolic", 76, d(31))]
        newest = health(home_with(old)).get("daily_newest") or {}
        self.assertEqual(newest.get("text"), f"Newest data is from {SAID[d(31)]}.")

    def test_a_day_from_another_year_says_its_year(self):
        h = health(home_with([apple("sleep_total", 7.5, d(400))]))
        self.assertEqual((h.get("daily_newest") or {}).get("text"), f"Newest data is from {SAID[d(400)]}.")

    def test_one_row_with_a_reading_in_30_days_says_nothing(self):
        h = health(home_with([apple("resting_hr", 58, d(45)), apple("steps", 8000, d(3))]))
        self.assertIsNone(h.get("daily_newest"))

    def test_no_daily_data_keeps_the_empty_state(self):
        h = health(home_with([]))
        self.assertEqual(h["daily"], [])
        self.assertIsNone(h.get("daily_newest"))


SHOWN = """
        { wait: "Newest data is from" },
        function () {
            var line = rig.byName("health-daily-newest");
            rig.say("line", line !== null && line.visible ? line.text + " | " + line.link : "");
            var heading = rig.byText("Daily", true), row = rig.byName("health-row");
            rig.say("under", heading !== null && line !== null && row !== null
                && line.mapToItem(null, 0, 0).y > heading.mapToItem(null, 0, 0).y
                && line.mapToItem(null, 0, 0).y < row.mapToItem(null, 0, 0).y);
            rig.click("Add ›", true);
        }, 1500,
        function () { rig.say("view", panel.view); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheWindowTest(unittest.TestCase):
    def test_the_line_sits_under_daily_and_add_opens_add_a_document(self):
        home = home_with([apple("resting_hr", 58, d(45)), apple("steps", 8000, d(40))])
        m = journey(home, "health", SHOWN, env={"VITRUVIAN_TODAY": scenarios.TODAY.isoformat()})
        self.assertEqual(m.get("line"), f"Newest data is from {SAID[d(40)]}. | Add ›", m)
        self.assertEqual(m.get("under"), "true", m)
        self.assertEqual(m.get("view"), "add", m)


if __name__ == "__main__":
    unittest.main()
