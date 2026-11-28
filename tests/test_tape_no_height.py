"""A tape value imported before any height is held to what any height Vitruvian takes allows (round 33, D1-6). A
tape site's bounds scale with the ideal at the height, so with no height an import kept anything: a 5,000 cm waist
from an export, before onboarding's height, showed "3,869%". With no height, the shortest height's low and the tallest
height's high bound it; a waist any man could have is kept. Every value is synthetic."""

import unittest

import helpers
from test_apple_health import HK, entries, make_zip, rec, run_import


class NoHeightTest(unittest.TestCase):
    def test_an_impossible_waist_is_skipped(self):
        home = helpers.new_home()
        out, _ = run_import(
            home, make_zip([rec(HK + "WaistCircumference", "5000", "2026-10-28 07:00:00 -0500", unit="cm")])
        )
        self.assertEqual(out["added"], 0)
        self.assertEqual(entries(home, "waist"), [])

    def test_a_waist_any_man_could_have_is_kept(self):
        home = helpers.new_home()
        out, _ = run_import(
            home, make_zip([rec(HK + "WaistCircumference", "96", "2026-10-28 07:00:00 -0500", unit="cm")])
        )
        self.assertEqual(out["added"], 1)


if __name__ == "__main__":
    unittest.main()
