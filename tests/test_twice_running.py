""" "Short twice running: go back one step" means two in a row, not a run (round 32, the bench's P6): under a setup that
avoids running it was refused for asking for "running", as "two sessions running" never was. A run asked for is still
refused."""

import unittest

from test_coach import check, valid_plan
from test_limits_fail_closed import planned

NOTE = {"experience": {"level": "3+", "note": "Enjoys rowing; avoids running."}}


def asks_for_running(out):
    return any('asks for "running"' in r for r in out.get("reasons", []))


class TwiceRunningTest(unittest.TestCase):
    def test_twice_in_a_row_is_no_run(self):
        home, b, _, _ = planned("", **NOTE)
        p = valid_plan(b)
        kind = next(iter(p["progression"]))
        p["progression"][kind] += " Short twice running: go back one step."
        out, _ = check(home, p)
        self.assertFalse(asks_for_running(out), out)
        self.assertEqual(out.get("ok"), True, out)

    def test_a_run_is_still_refused(self):
        home, b, _, _ = planned("", **NOTE)
        out, _ = check(home, valid_plan(b, habits=["Go running twice a week"]))
        self.assertTrue(asks_for_running(out), out)


if __name__ == "__main__":
    unittest.main()
