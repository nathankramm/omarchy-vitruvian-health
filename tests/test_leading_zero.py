"""Round 62, R62-2: tesseract read hs-CRP 0.4 as "04" from a phone photo, and Vitruvian saved it on its own as 4.0
mg/L. A value written with a zero and then a digit may have lost its decimal point: it waits for a look. Synthetic."""

import json
import os
import unittest

from test_add import check, row, start_add, write_proposal
from vitruvian import proposal


def checked(rows, **top):
    home, rid = start_add()
    write_proposal(home, rid, rows, **top)
    out, code = check(home)
    assert code == 0, out
    return home, out


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


def status(out):
    return {r["row"]: r["status"] for r in out["rows"]}


class LeadingZeroTest(unittest.TestCase):
    """R62-2: tesseract read hs-CRP 0.4 as "04", and it was saved on its own as 4.0 mg/L."""

    def test_a_value_starting_with_a_zero_then_a_digit_waits(self):
        rows = [
            row(1, "hs_crp", "HS CRP", "04", "mg/L"),
            row(2, "hba1c", "HEMOGLOBIN A1c", "05.2", "%"),
            row(3, "ldl_c", "LDL-CHOLESTEROL", "0121", "mg/dL"),
            row(4, "hs_crp", "HS CRP", "<03", "mg/L", date="10/15/2026"),
        ]
        home, out = checked(rows)
        self.assertEqual(status(out), {1: "check", 2: "check", 3: "check", 4: "check"}, out["rows"])
        self.assertEqual(saved(home), [])
        for r in out["rows"]:
            self.assertTrue(r["reason"].endswith(proposal.READ_RIGHT), r)

    def test_a_decimal_a_zero_and_a_ten_are_read_as_before(self):
        rows = [
            row(1, "hs_crp", "HS CRP", "0.4", "mg/L"),
            row(2, "hba1c", "HEMOGLOBIN A1c", "5.2", "%"),
            row(3, "hs_crp", "HS CRP", "10", "mg/L", date="10/15/2026"),
            row(4, "ldl_c", "LDL-CHOLESTEROL", "100", "mg/dL"),
        ]
        home, out = checked(rows)
        self.assertEqual(status(out), {1: "ok", 2: "ok", 3: "ok", 4: "ok"}, out["rows"])
        self.assertEqual(len(saved(home)), 4)

    def test_the_rule_by_its_written_forms(self):
        for text in ("04", "07", "012", " 04", "<04", "≤ 07", "-04", "00", "0004"):
            with self.subTest(text=text):
                self.assertTrue(proposal.leading_zero(text))
        for text in ("0.4", "0", "10", "0,4", "100", ".4", "4", "<0.5", "0.04"):
            with self.subTest(text=text):
                self.assertFalse(proposal.leading_zero(text))


if __name__ == "__main__":
    unittest.main()
