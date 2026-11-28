"""A weigh-in saved just before travelling west stays (round 35, F-8; R30-F-6). Saved on Oct 31 in Auckland, it is
dated Oct 31; in Chicago it is still Oct 30, so the value read as future-dated and left the bar, Body and "Last …" with
no word until local midnight. It was entered at an instant that is today here, so it counts. A value with a bare date
ahead of today still doesn't."""

import unittest

import helpers
import scenarios

AUCKLAND = {"VITRUVIAN_NOW": "2026-10-31T07:00:00+13:00"}


def placeholder(home):
    card, _ = helpers.run(home, "card", today="2026-10-30")
    return card["dropdown"]["weight"]["placeholder"]


class WestTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        self.before = placeholder(self.home)

    def test_the_weigh_in_saved_in_auckland_counts_in_chicago(self):
        out, code = helpers.run(self.home, "log-weight", "213.9", today="2026-10-31", env=AUCKLAND)
        self.assertEqual((code, out.get("ok")), (0, True), out)
        self.assertNotEqual(self.before, "Last 213.9")
        self.assertEqual(placeholder(self.home), "Last 213.9")

    def test_a_value_dated_ahead_with_no_time_waits(self):
        helpers.write_index(
            self.home,
            scenarios.mockup() + [helpers.entry("weight", 77.7, "2026-10-31", source="document", unit="kg")],
        )
        self.assertEqual(placeholder(self.home), self.before)


if __name__ == "__main__":
    unittest.main()
