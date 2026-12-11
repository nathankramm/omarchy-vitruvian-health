"""Ambiguous dates (round 25, review #21): a document's date valid both ways as two different days (03/04/2026) is
held by the parser when nothing says which way round. Round 64 (the owner: "i don't like the dates = often") reads it
by the computer's locale, then Units, when neither the document nor its agent says (tests/test_date_order.py)."""

import datetime as dt
import unittest

import helpers
from vitruvian import parse

TODAY = dt.date(2026, 11, 11)


class TheDateTest(unittest.TestCase):
    def test_both_ways_is_held_in_either_units(self):
        for units in ("us", "metric"):
            day, why = parse.date("03/04/2026", units, TODAY)
            self.assertIsNone(day, units)
            self.assertEqual(why, parse.DAY_MONTH_UNCLEAR)

    def test_one_way_only_reads(self):
        self.assertEqual(parse.date("13/04/2026", "metric", TODAY)[0], dt.date(2026, 4, 13))
        self.assertEqual(parse.date("04/13/2026", "us", TODAY)[0], dt.date(2026, 4, 13))

    def test_the_same_day_both_ways_reads(self):
        self.assertEqual(parse.date("05/05/2026", "us", TODAY)[0], dt.date(2026, 5, 5))

    def test_iso_is_never_unclear(self):
        self.assertEqual(parse.date("2026-03-04", "metric", TODAY)[0], dt.date(2026, 3, 4))


class ReadByTheComputerTest(unittest.TestCase):
    def test_a_us_computer_reads_it_month_first_in_either_units(self):
        from test_lab_range_data import person

        for units in ("us", "metric"):
            home = person()
            out, code = propose_dated(home, units)
            self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 0), (units, out))
            self.assertEqual(out["rows"][0]["date"], "2026-03-04", units)


def propose_dated(home, units):
    import json
    import os

    from test_coach import read

    out, code = helpers.run(home, "--units", units, "add-text", "LDL 104 mg/dL, collected 03/04/2026")
    assert code == 0, out
    req = read(home, "request.json")
    row = {
        "row": 1,
        "page": 1,
        "metric": "ldl_c",
        "label_as_written": "LDL-C",
        "value_as_written": "104",
        "unit_as_written": "mg/dL",
        "date_as_written": "03/04/2026",
        "lab_range_as_written": None,
    }
    proposal = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"], "kind": "lab report"},
        "rows": [row],
        "notes": "",
    }
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    return helpers.run(home, "--units", units, "proposal-check")


if __name__ == "__main__":
    unittest.main()
