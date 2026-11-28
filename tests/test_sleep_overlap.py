"""A night's sleep is the time it covers, and a nap is not the night (round 33, A-5). Minutes were added up per
record, so a source writing a whole-night "asleep" record beside its stages doubled the night (960 minutes for 8 hours),
and a nap ending the same day joined the night's total, while WHOOP's naps were left out. A night is now the time its
records cover, an overlap once, and a day's sleep its longest session. Every export is synthetic."""

import unittest

import helpers
import scenarios
from test_apple_health import entries, make_zip, run_import, sleep


def minutes(lines):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    run_import(home, make_zip(lines))
    return {e["date"][:10]: e["value"] for e in entries(home, "sleep_total")}


class OverlapTest(unittest.TestCase):
    def test_a_whole_night_record_beside_its_stages(self):
        got = minutes(
            [
                sleep("AsleepUnspecified", "2026-10-26 23:00:00 -0500", "2026-10-27 07:00:00 -0500"),
                sleep("AsleepCore", "2026-10-26 23:00:00 -0500", "2026-10-27 03:00:00 -0500"),
                sleep("AsleepDeep", "2026-10-27 03:00:00 -0500", "2026-10-27 07:00:00 -0500"),
            ]
        )
        self.assertEqual(got, {"2026-10-27": 480})

    def test_a_nap_is_not_the_night(self):
        got = minutes(
            [
                sleep("AsleepCore", "2026-10-26 23:30:00 -0500", "2026-10-27 06:15:00 -0500"),
                sleep("AsleepCore", "2026-10-27 14:00:00 -0500", "2026-10-27 15:30:00 -0500"),
            ]
        )
        self.assertEqual(got, {"2026-10-27": 405})


if __name__ == "__main__":
    unittest.main()
