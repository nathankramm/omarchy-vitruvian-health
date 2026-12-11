"""Round 38, B-7 (R30-B-6): Remove, then another Add, then Restore brought back the saved values and lost the rows that
waited in Review: in neither the record nor Review, and nothing said. Every record is synthetic."""

import os
import unittest

import helpers
from test_add import LIPIDS, check, row, start_add, write_proposal


class RestoreAfterAnotherAddTest(unittest.TestCase):
    def setUp(self):
        self.home, self.rid = start_add()
        write_proposal(self.home, self.rid, LIPIDS[:1] + [row(7, "ldl_c", "LDL", "2.7", "mg/dL")])
        out, _ = check(self.home)
        self.assertEqual((out["saved"], out["waiting"]), (1, 1))
        helpers.run(self.home, "undo", self.rid)

    def another_add_done(self):
        out, code = helpers.run(self.home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        other = out["request_id"]
        write_proposal(self.home, other, [row(1, "bp_systolic", "BP", "128", "mmHg", date="10/29/2026")])
        out, _ = check(self.home)
        self.assertEqual(out.get("saved"), 1, out)
        return other

    def test_the_rows_come_back_once_the_other_is_done(self):
        self.another_add_done()
        out, code = helpers.run(self.home, "restore", self.rid)
        self.assertEqual((code, out["restored"], out["held"]), (0, 1, True), out)
        card, _ = helpers.run(self.home, "card")
        self.assertEqual([r["row"] for r in card["held"]["rows"]], [7])
        self.assertEqual(card["held"]["id"], self.rid)
        # and the line works under its own request: the row is corrected and kept
        out, code = helpers.run(self.home, "fix-row", self.rid, "7", "107", "mg/dL")
        self.assertEqual(code, 0, out)
        out, code = helpers.run(self.home, "approve", self.rid, "7")
        self.assertEqual((code, out.get("approved")), (0, 1), out)

    def test_another_review_open_holds_it_said(self):
        out, _ = helpers.run(self.home, "add-text", "BP 128/82 this morning")
        write_proposal(self.home, out["request_id"], [row(1, "bp_systolic", "BP", "1280", "mmHg")])
        check(self.home)
        self.assertTrue(os.path.exists(os.path.join(self.home, "proposal.json")))
        out, code = helpers.run(self.home, "restore", self.rid, check=False)
        self.assertNotEqual(code, 0, out)
        self.assertEqual(out["error"], "Keep or drop the values waiting in Records first, then Restore this.")


if __name__ == "__main__":
    unittest.main()
