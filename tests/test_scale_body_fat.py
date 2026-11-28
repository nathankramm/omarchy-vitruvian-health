"""A scale's body fat waits for a look before it counts as measured (round 30, M18). "Smart scale: body fat 12%" typed,
or in a CSV, counted as Measured: at a 100 cm waist it turned a cut into a hold and fat to lose into none. A body fat
whose row and document name no scan (DEXA, BodPod, hydrostatic) is held in Review, to be confirmed only if a scan took
it; a health export's scale reading is already kept and never used (D141, D144). Every value is synthetic."""

import unittest

from test_add import by_row, check, row, start_add, write_proposal
from vitruvian import proposal


class BasisTest(unittest.TestCase):
    def test_a_scales_reading_waits(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "body_fat_pct", "Smart scale: body fat", "12", "%")])
        got = by_row(check(home)[0])[1]
        self.assertEqual(got["status"], "check")
        self.assertEqual(got["reason"], proposal.SCALE_BODY_FAT)

    def test_a_dexa_row_is_ready(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "body_fat_pct", "DXA total body fat", "18.6", "%")])
        self.assertEqual(by_row(check(home)[0])[1]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
