"""An imported tape value keeps the check-in's bounds (round 28, review A6): a 34 cm waist from an export skipped them,
blanked the body fat and read "18.1 in to your ideal". With the height known, a tape site outside half to twice its
ideal is skipped and counted, as an out-of-bounds weight always was. Every export is synthetic."""

import unittest

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import


class TapeBoundsTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_34_cm_waist_is_skipped(self):
        out, code = run_import(
            self.home, make_zip([rec(HK + "WaistCircumference", "34", "2026-10-02 07:00:00 -0500", unit="cm")])
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(entries(self.home, "waist"), [])

    def test_a_real_waist_is_kept(self):
        run_import(self.home, make_zip([rec(HK + "WaistCircumference", "36", "2026-10-02 07:00:00 -0500", unit="in")]))
        self.assertEqual([e["value"] for e in entries(self.home, "waist")], [91.44])


if __name__ == "__main__":
    unittest.main()
