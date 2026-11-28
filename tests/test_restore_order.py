"""Round 40, M4 (R38-B-1, R35-B-3) and B-4: a restore placed the record's files in name order, so the waiting Add's
proposal came before its request and the Add read as still waiting for the agent ("Waiting for Codex's answer…" with
Stop waiting, and the next Add took the rows); and a restore cut off after the request was placed was finished by the
next verb with the request, and so the rows, taken away. The restored proposal answers its request now, and a restore
run again keeps what it placed. Every value is synthetic."""

import os
import unittest

import helpers
from test_backup import a_record, backed_up
from test_backup_waiting_rows import restored, waiting
from vitruvian import backup, cli


class AnsweredTest(unittest.TestCase):
    def test_the_restored_add_waits_for_no_one(self):
        home = a_record()
        rid = waiting(home)
        restored(home, backed_up(home))
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["review"]["id"], rid, card["review"])
        self.assertFalse(card["waiting"]["add"], card["waiting"])
        self.assertNotIn("Waiting for", str((card.get("activity") or {}).get("text")))
        self.assertGreaterEqual(
            os.stat(os.path.join(home, "proposal.json")).st_mtime, os.stat(os.path.join(home, "request.json")).st_mtime
        )


class Cut(BaseException):
    pass


class CutRestoreTest(unittest.TestCase):
    def test_a_restore_cut_after_its_request_keeps_the_rows(self):
        home = a_record()
        rid = waiting(home)
        path = backed_up(home)
        env = dict(os.environ, VITRUVIAN_HOME=home, VITRUVIAN_TODAY="2026-10-30", TZ="America/Chicago")
        ctx = cli.Ctx(env, "", "auto")
        real = os.replace

        def cut(src, dst):
            real(src, dst)
            if os.path.basename(dst) == "request.json" and backup.RESTORING in src:
                raise Cut()

        os.replace = cut
        try:
            with self.assertRaises(Cut):
                backup.restore(ctx, path)
        finally:
            os.replace = real
        self.assertTrue(os.path.isdir(os.path.join(home, backup.RESTORING)))
        # the next verb finishes the restore
        card, _ = helpers.run(home, "card")
        self.assertFalse(os.path.isdir(os.path.join(home, backup.RESTORING)))
        self.assertEqual((card["review"] or {}).get("id"), rid, card["review"])
        self.assertTrue(os.path.exists(os.path.join(home, "request.json")))


if __name__ == "__main__":
    unittest.main()
