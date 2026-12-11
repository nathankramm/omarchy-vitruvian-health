"""Review › Fix keeps the person's correction (round 30, H7). Vitamin D misread as 31 and fixed to 37 stayed held for
its date; the Fix boxes then showed 31 again, and once the date was typed, 31 was saved as the person's own fix. The
boxes now start from the last fix, and a fix adds to the one before it, so a row needing a value and a date can be
finished one fix at a time (G-3). Every value is synthetic."""

import unittest

import helpers
from test_add import check, row, start_add, write_proposal
from vitruvian.store import Store

HELD_DATE = "11/05/2026"  # day and month unclear: the document's own 10/14/2026 disagrees with its reader's "dmy"
ONE_WAY = row(2, "total_cholesterol", "CHOL", "182", "mg/dL", "10/14/2026")


def review_row(home, n):
    card, _ = helpers.run(home, "card", today="2026-11-13")
    return next(r for r in card["held"]["rows"] if r["row"] == n)


def saved(home, metric):
    return [e for e in Store(home).read_index()[0] if e["metric"] == metric and not e.get("void")]


class FixKeepsTest(unittest.TestCase):
    def setUp(self):
        self.home, self.rid = start_add()
        rows = [row(1, "vitamin_d_25oh", "Vitamin D, 25-OH", "31", "ng/mL", HELD_DATE), ONE_WAY]
        write_proposal(self.home, self.rid, rows, date_order="dmy")
        # checked on the day the rest of the test runs: on Oct 30, Nov 5 is a day still to come, so the date reads one
        # way only (round 40, M2)
        helpers.run(self.home, "proposal-check", today="2026-11-13")

    def fix(self, value, unit, date=None):
        args = ["fix-row", self.rid, "1", value, unit] + (["--date", date] if date else [])
        out, code = helpers.run(self.home, *args, today="2026-11-13")
        self.assertEqual(code, 0, out)
        return out["row"]

    def test_the_boxes_start_from_the_last_fix(self):
        self.assertEqual(review_row(self.home, 1)["fix_value"], "31")
        got = self.fix("37", "ng/mL")
        self.assertEqual(got["status"], "held")
        boxes = review_row(self.home, 1)
        self.assertEqual((boxes["fix_value"], boxes["fix_unit"], boxes["fix_date"]), ("37", "ng/mL", ""))

    def test_the_reviews_sequence_saves_37(self):
        self.fix("37", "ng/mL")
        boxes = review_row(self.home, 1)
        got = self.fix(boxes["fix_value"], boxes["fix_unit"], "2026-11-05")
        self.assertEqual(got["status"], "ok")
        out, code = helpers.run(self.home, "approve", self.rid, "1", "--via", "window", today="2026-11-13")
        self.assertEqual(code, 0, out)
        self.assertEqual([e["value"] for e in saved(self.home, "vitamin_d_25oh")], [37.0])

    def test_a_later_fix_keeps_the_date(self):
        self.fix("37", "ng/mL", "2026-11-05")
        got = self.fix("38", "ng/mL")
        self.assertEqual((got["date"], got["status"]), ("2026-11-05", "ok"))


class UnitThenDateTest(unittest.TestCase):
    """G-3: TSH 2.1 with no unit and an unclear date, fixed one box at a time."""

    def test_it_finishes(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "tsh", "TSH", "2.1", None, "11/02/2026")])
        check(home)
        out, _ = helpers.run(home, "fix-row", rid, "1", "2.1", "", "--date", "2026-11-02", today="2026-11-13")
        self.assertEqual(out["row"]["status"], "held")
        boxes = review_row(home, 1)
        self.assertEqual(boxes["fix_date"], "2026-11-02")
        out, _ = helpers.run(home, "fix-row", rid, "1", boxes["fix_value"], "mIU/L", today="2026-11-13")
        self.assertEqual(out["row"]["status"], "ok", out)


class WindowTest(unittest.TestCase):
    def test_the_boxes_read_the_last_fix(self):
        with open(f"{helpers.REPO}/qml/HeldValues.qml", encoding="utf-8") as f:
            text = f.read()
        for name, field in (("fix-value", "fix_value"), ("fix-unit", "fix_unit")):
            at = text.index(f'objectName: "{name}"')
            self.assertIn(f"text: line.modelData.{field}", text[at : text.index("}", at)])
        at = text.index("id: fixDate")
        self.assertIn("text: line.modelData.fix_date", text[at : text.index("}", at)])


if __name__ == "__main__":
    unittest.main()
