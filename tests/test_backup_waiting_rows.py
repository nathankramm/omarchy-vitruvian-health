"""Round 35, B-3, and round 38, H7: rows waiting in Review, and the fixes typed on them, were in neither backup; then a
backup kept the proposal but not the request it answers, and a restore locked Add, a typed note and Make a plan for
good ("Check the values waiting in Review first.", while Discard said nothing waited). The waiting Add's request goes
with its proposal now, in both backups; a proposal restored without one is left out, said. Every value is synthetic."""

import os
import unittest
import zipfile

import helpers
from test_add import LAB, row, write_proposal
from test_backup import a_record, backed_up
from vitruvian import backup

HELD = [row(1, "ldl_c", "LDL", "104", "mg/dL", date="03/04/2026")]


def waiting(home):
    """A lab whose date reads both ways waits in Review: (the request's id)."""
    out, code = helpers.run(home, "add", LAB)
    assert code == 0, out
    rid = out["request_id"]
    write_proposal(home, rid, HELD)
    helpers.run(home, "proposal-check", "--request", rid)
    card, _ = helpers.run(home, "card")
    assert card["review"] and card["review"]["id"], card["review"]
    return rid


def restored(home, path):
    got, code = helpers.run(home, "restore-backup", path, "--confirm", "restore")
    assert code == 0, got
    return got


class WaitingRowsTest(unittest.TestCase):
    def test_the_request_goes_with_its_proposal(self):
        home = a_record()
        waiting(home)
        with zipfile.ZipFile(backed_up(home)) as zf:
            self.assertTrue({"proposal.json", "request.json"} <= set(zf.namelist()), zf.namelist())

    def test_after_a_restore_add_discard_and_make_a_plan_all_work(self):
        home = a_record()
        rid = waiting(home)
        path = backed_up(home)
        got = restored(home, path)
        self.assertNotIn(backup.LEFT_OUT, got["text"])
        card, _ = helpers.run(home, "card")
        self.assertEqual((card["review"]["id"], card["review"]["ok"]), (rid, True), card["review"])
        out, code = helpers.run(home, "discard", rid)
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "add", LAB)
        self.assertEqual(code, 0, out)
        helpers.run(home, "add-stop")
        card, _ = helpers.run(home, "card")
        self.assertNotEqual(card["coach"]["reason"], "Check the values waiting in Review first.", card["coach"])

    def test_the_before_restore_backup_keeps_them_too(self):
        home = a_record()
        rid = waiting(home)
        other = a_record()
        got = restored(home, backed_up(other))
        with zipfile.ZipFile(got["before"]) as zf:
            self.assertTrue({"proposal.json", "request.json"} <= set(zf.namelist()), zf.namelist())
        restored(home, got["before"])
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["review"]["id"], rid, card["review"])

    def test_a_proposal_without_its_request_is_left_out_never_a_lock(self):
        """A backup that kept the proposal alone, as one made before round 39 did: it is left out, and said."""
        home = a_record()
        rid = waiting(home)
        os.unlink(os.path.join(home, "request.json"))
        bare = backed_up(home)
        with zipfile.ZipFile(bare) as zf:
            self.assertIn("proposal.json", zf.namelist())
            self.assertNotIn("request.json", zf.namelist())
        got = restored(home, bare)
        self.assertIn(backup.LEFT_OUT, got["text"])
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        out, code = helpers.run(home, "add", LAB)
        self.assertEqual(code, 0, out)
        self.assertNotEqual(out.get("request_id"), rid)


if __name__ == "__main__":
    unittest.main()
