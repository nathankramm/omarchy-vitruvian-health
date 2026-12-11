"""Confirm all saves only the rows with no warning of their own (round 63, item 46 and R62-4): it saved every row that
could be saved, those Review held for a look too ("Your agent wasn't sure of this value", a label naming someone
else), so one press after the date question put round 62's misreads in the record. A row with its own warning is
confirmed, or fixed, alone. Synthetic."""

import json
import os
import unittest

import helpers
from test_dates_either_way import propose, rows
from test_lab_range_data import person


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


def review(home):
    card, _ = helpers.run(home, "--units", "us", "card")
    return card["review"]


class ConfirmAllCleanTest(unittest.TestCase):
    def setUp(self):
        self.home = person()
        unsure = rows(3)
        unsure[2]["unsure"] = True
        self.rid, out = propose(self.home, unsure)
        assert out.get("ok"), out
        helpers.run(self.home, "--units", "us", "date-order", self.rid, "mdy")

    def test_the_label_counts_the_rows_with_no_warning(self):
        r = review(self.home)
        self.assertEqual([row["clean"] for row in r["rows"]], [True, True, False], r["rows"])
        self.assertEqual(r["all_label"], "Confirm 2 of 3")

    def test_all_rows_clean_says_confirm_all_and_the_count(self):
        home = person()
        rid, _ = propose(home, rows(3))
        helpers.run(home, "--units", "us", "date-order", rid, "mdy")
        self.assertEqual(review(home)["all_label"], "Confirm all 3")

    def test_one_clean_row_has_no_confirm_all(self):
        """One row with no warning is its own Confirm: no "Confirm 1 of 2" beside it."""
        home = person()
        two = rows(2)
        two[1]["unsure"] = True
        rid, _ = propose(home, two)
        helpers.run(home, "--units", "us", "date-order", rid, "mdy")
        r = review(home)
        self.assertEqual([row["clean"] for row in r["rows"]], [True, False], r["rows"])
        self.assertEqual(r["all_label"], "")

    def test_confirm_all_refuses_a_row_with_its_own_warning_and_saves_nothing(self):
        out, code = helpers.run(self.home, "--units", "us", "approve", self.rid, "1", "2", "3", "--all")
        self.assertEqual(code, 1, out)
        self.assertEqual(out.get("error"), "Confirm each value with a warning on its own.", out)
        self.assertEqual(saved(self.home), [])

    def test_confirm_all_saves_the_clean_rows_and_the_warned_one_waits(self):
        out, code = helpers.run(self.home, "--units", "us", "approve", self.rid, "1", "2", "--all")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(saved(self.home)), 2)
        r = review(self.home)
        self.assertEqual([row["row"] for row in r["rows"]], [3])
        # alone, its own Confirm still saves it
        out, code = helpers.run(self.home, "--units", "us", "approve", self.rid, "3")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(saved(self.home)), 3)

    def test_the_window_sends_only_the_clean_rows_with_all(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Review.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertTrue('root.save(root.review.rows.filter(r => r.clean), ["--all"])' in qml, "Review.qml")
        self.assertFalse("root.review.rows.filter(r => r.savable)" in qml, "Review.qml")


if __name__ == "__main__":
    unittest.main()
