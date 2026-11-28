"""A re-import after a time-zone change brings no reading twice (round 33's plausible low). An import's key held the
reading's local time with its offset, so an export that renders the same weigh-in at "08:00 -0400" after a move, where
the first said "07:00 -0500", added it again: two weights for one weigh-in. A key now matches an old one by its instant;
the keys already in a record stay as they were written, so nothing kept is read differently. Every value is
synthetic."""

import unittest

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import
from vitruvian import imports


class ZoneTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_the_same_instant_in_another_zone_is_kept_once(self):
        run_import(self.home, make_zip([rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")]))
        moved = [rec(HK + "BodyMass", "95", "2026-10-28 08:00:00 -0400", unit="kg")]
        out, _ = run_import(self.home, make_zip(moved))
        self.assertEqual((out["added"], out["updated"], out["unchanged"]), (0, 0, 1))
        self.assertEqual(len(entries(self.home, "weight")), 1)

    def test_a_changed_value_at_that_instant_supersedes(self):
        run_import(self.home, make_zip([rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")]))
        moved = [rec(HK + "BodyMass", "95.5", "2026-10-28 08:00:00 -0400", unit="kg")]
        out, _ = run_import(self.home, make_zip(moved))
        self.assertEqual((out["added"], out["updated"]), (0, 1))

    def test_another_instant_is_another_reading(self):
        run_import(self.home, make_zip([rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")]))
        out, _ = run_import(self.home, make_zip([rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0400", unit="kg")]))
        self.assertEqual(out["added"], 1)

    def test_a_day_key_stays_a_day(self):
        self.assertEqual(imports.instant_key("resting_hr|2026-10-28|"), "resting_hr|2026-10-28|")
        self.assertEqual(
            imports.instant_key("weight|2026-10-28T08:00:00-04:00|Scale"),
            imports.instant_key("weight|2026-10-28T07:00:00-05:00|Scale"),
        )


if __name__ == "__main__":
    unittest.main()
