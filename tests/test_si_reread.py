"""The same lab panel in SI units, added again, is the same reading (round 33, A-4). A value is stored to 4 places, but
the second read was compared unrounded, so a value converted by a factor that never ends (LDL-C 2.9 mmol/L, total
cholesterol 5.2 mmol/L, testosterone 15.2 nmol/L) never matched itself: Review said "This document read differently
last time", and the second copy was never "Already in your record". Both now compare at the stored precision. Every
value is synthetic."""

import datetime as dt
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import proposal, units
from vitruvian.record import Record

DAY = "2026-11-10"
SHA = "a" * 64


def kept(metric, canonical):
    e = {"id": "E1", "metric": metric, "value": proposal.stored(canonical), "unit": "mg/dL", "date": DAY}
    e |= {"source": "document", "doc": {"sha256": SHA}, "proposal": "P1", "recorded": DAY + "T09:00:00-06:00"}
    return Record([e], dt.date(2026, 11, 15))


class RereadTest(unittest.TestCase):
    def test_a_converted_value_matches_itself(self):
        for metric, value, unit in (("ldl_c", 2.9, "mmol/L"), ("total_cholesterol", 5.2, "mmol/L")):
            canonical = units.to_canonical(metric, value, unit)
            with self.subTest(metric=metric):
                record = kept(metric, canonical)
                read = {"metric": metric, "value": canonical}
                self.assertEqual(proposal._read_before(read, DAY, record, (SHA, "P2")), "")
                self.assertTrue(proposal._duplicate(record, metric, DAY, canonical))

    def test_another_value_still_reads_differently(self):
        canonical = units.to_canonical("ldl_c", 2.9, "mmol/L")
        record = kept("ldl_c", canonical)
        read = {"metric": "ldl_c", "value": units.to_canonical("ldl_c", 3.9, "mmol/L")}
        self.assertEqual(proposal._read_before(read, DAY, record, (SHA, "P2")), proposal.READ_DIFFERENTLY)


if __name__ == "__main__":
    unittest.main()
