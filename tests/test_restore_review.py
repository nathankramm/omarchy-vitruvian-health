"""Restore puts back the rows Remove took out of Review (round 30, B-6; round 35, B-5). Remove of a document whose
Review still waited archived that Review as discarded, a fix typed on its row included, and Restore brought back only
the saved values: the person had to add the document again and redo the fix. Remove of an import run dropped its held
days the same way. Remove still takes them out of Review; Restore, offered while Records stays open, returns them."""

import os
import unittest

import helpers
from test_add import LIPIDS, check, start_add, write_proposal
from test_hrv_held import hrv_values, the_reviews_case
from test_intake_autosave import HELD
from vitruvian import held_imports, import_runs, store


def card(home):
    return helpers.run(home, "card")[0]


class DocumentTest(unittest.TestCase):
    def setUp(self):
        self.home, self.rid = start_add()
        write_proposal(self.home, self.rid, LIPIDS + [HELD])
        out, _ = check(self.home)
        self.assertEqual((out["saved"], out["waiting"]), (5, 1))
        out, code = helpers.run(self.home, "fix-row", self.rid, "7", "107", "mg/dL")
        self.assertEqual(code, 0, out)

    def test_restore_opens_the_review_again_with_its_fix(self):
        out, code = helpers.run(self.home, "undo", self.rid)
        self.assertEqual((code, out["undone"]), (0, 5), out)
        self.assertIsNone(card(self.home)["review"])
        out, code = helpers.run(self.home, "restore", self.rid)
        self.assertEqual((code, out["restored"], out["review"]), (0, 5, True), out)
        review = card(self.home)["review"]
        self.assertEqual([r["row"] for r in review["rows"]], [7])
        self.assertEqual(review["rows"][0]["fix_value"], "107")
        self.assertFalse(os.path.exists(os.path.join(self.home, "proposals", f"{self.rid}.json")))

    def test_a_newer_request_holds_it_until_that_one_is_done(self):
        """Round 38, B-7: Restore after another Add brought back the saved values and lost the rows that waited, with
        nothing said. It waits now, said, and opens the Review once the other document is done."""
        helpers.run(self.home, "undo", self.rid)
        out, code = helpers.run(self.home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        out, code = helpers.run(self.home, "restore", self.rid, check=False)
        self.assertNotEqual(code, 0, out)
        self.assertIn("Restore this when it finishes", out["error"])
        self.assertFalse(os.path.exists(os.path.join(self.home, "proposal.json")))


class ImportRunTest(unittest.TestCase):
    def setUp(self):
        self.home, _ = the_reviews_case()
        self.run_id = next(e["import"] for e in store.Store(self.home).read_index()[0] if e.get("import"))

    def test_restore_returns_its_held_days(self):
        out, code = helpers.run(self.home, "undo", self.run_id)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(self.home)["review"])
        out, code = helpers.run(self.home, "restore", self.run_id)
        self.assertEqual((code, out["review"]), (0, True), out)
        review = card(self.home)["review"]
        self.assertIsNotNone(review, "the held days are back, and Review shows nothing")
        self.assertEqual(len(review["rows"]), 3)
        self.assertEqual(len(hrv_values(self.home)), 25)
        log = store.Store(self.home).read_json(import_runs.log_name(self.run_id))
        self.assertNotIn(held_imports.PARKED, log)

    def test_they_go_with_the_run_once_restore_is_gone(self):
        helpers.run(self.home, "undo", self.run_id)
        out, code = helpers.run(self.home, "forget", self.run_id)
        self.assertEqual(code, 0, out)
        self.assertEqual(held_imports.parked(store.Store(self.home), self.run_id), [])
        self.assertIsNone(card(self.home)["review"])


if __name__ == "__main__":
    unittest.main()
