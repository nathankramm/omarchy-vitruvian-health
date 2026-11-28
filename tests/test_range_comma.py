"""A lab range printed with decimal commas is read as decimals at both ends (round 33, A-6). "0,450-4,500", a common
European TSH printout, was read as 450–4500, so a TSH of 2.1 read "under" the lab's range, carried the gate's doctor
note and held the plan, and a TSH of 6.0 read "under" too, the wrong side. A comma after a lone 0, or before one, two
or four digits, is a decimal mark, and the rest of that range reads the same way; "1,500-4,500" stays thousands.
Every value is synthetic."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import brief


def tsh(value, printed):
    return {"id": "x", "metric": "tsh", "value": value, "unit": "mIU/L", "lab_range": printed, "date": "2026-10-01"}


class CommaTest(unittest.TestCase):
    def test_three_decimals_after_a_comma(self):
        self.assertEqual(brief.range_status(tsh(2.1, "0,450-4,500")), "in")
        self.assertEqual(brief.range_status(tsh(6.0, "0,450-4,500")), "over")
        self.assertEqual(brief.range_status(tsh(0.3, "0,450-4,500")), "under")

    def test_the_other_ways_stay(self):
        self.assertEqual(brief._range_numbers("tsh", "0,45-4,5")[0], "0.45-4.5")
        self.assertEqual(brief._range_numbers("tsh", "1,500-4,500")[0], "1500-4500")
        self.assertEqual(brief._range_numbers("tsh", "150-4,500")[0], "150-4500")


if __name__ == "__main__":
    unittest.main()
