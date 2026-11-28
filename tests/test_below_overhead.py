"""The bench's P8 summary "pressing that stays below overhead" was refused for asking for "overhead" (round 31's
Skipped list): a move said to stay below, beneath or short of itself is spared, as "never overhead" is."""

import unittest

from test_coach import check, valid_plan
from test_limits_fail_closed import planned


class BelowOverheadTest(unittest.TestCase):
    LIMITS = "Left shoulder aches pressing overhead and on dips."

    def test_below_overhead_spares_the_move(self):
        home, b, _, _ = planned(self.LIMITS)
        p = valid_plan(b, summary="Every press stays below overhead, so the left shoulder is spared.")
        out, code = check(home, p)
        self.assertFalse(any('asks for "overhead"' in r for r in out.get("reasons", [])), out)

    def test_overhead_is_still_refused(self):
        home, b, _, _ = planned(self.LIMITS)
        out, code = check(home, valid_plan(b, habits=["Press the dumbbells overhead every morning"]))
        self.assertTrue(any('asks for "overhead"' in r for r in out.get("reasons", [])), out)


if __name__ == "__main__":
    unittest.main()
