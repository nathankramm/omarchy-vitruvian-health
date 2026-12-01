"""Round 42, B4: after "Weight waits for you. … Start check-in to confirm or fix it.", Back up then Restore from a
backup dropped the kept reading, the "before restore" zip didn't hold it, and the restore named nothing lost. A reading
that waits goes into a backup and comes back with Restore; one the backup doesn't hold is named, and is in the backup
saved before it. Every value is synthetic."""

import json
import os
import unittest
import zipfile

import helpers
from test_backup import a_record, backed_up

SITES = [{"id": "weight", "label": "Weight"}]
WEIGHT = {"readings": ["150"], "unit": "lb"}


def left_at_its_question(home):
    """A 150 lb weight against the sample's 199.8 lb, left by a close: it waits for Start check-in."""
    draft = {"values": {}, "pending": {"weight": WEIGHT}, "confirm": [], "sites": SITES, "index": 0, "typed": ["150"]}
    out, code = helpers.run(home, "checkin-draft", "leave", json.dumps({"id": "w1", "draft": draft}))
    assert code == 0 and out["saved"] == [], out
    card, _ = helpers.run(home, "card")
    assert card["checkin_draft"]["state"] == "kept", card["checkin_draft"]


def restored(home, path):
    got, code = helpers.run(home, "restore-backup", path, "--confirm", "restore")
    assert code == 0, got
    return got


class WaitingReadingTest(unittest.TestCase):
    def test_a_backup_holds_it_and_restore_brings_it_back(self):
        home = a_record()
        left_at_its_question(home)
        path = backed_up(home)
        with zipfile.ZipFile(path) as zf:
            self.assertIn("checkin-draft.json", zf.namelist())
        restored(home, path)
        card, _ = helpers.run(home, "card")
        kept = card["checkin_draft"]
        self.assertEqual((kept or {}).get("state"), "kept", kept)
        self.assertEqual(kept["draft"]["pending"], {"weight": WEIGHT})

    def test_one_the_backup_lacks_is_named_and_kept_in_the_backup_before_it(self):
        home = a_record()
        path = backed_up(home)
        left_at_its_question(home)
        got = restored(home, path)
        self.assertIn(
            "Weight waited for your check-in and isn't in this backup: it is in your record before it.", got["text"]
        )
        with zipfile.ZipFile(got["before"]) as zf:
            self.assertIn("checkin-draft.json", zf.namelist())

    def test_a_check_in_with_nothing_waiting_adds_nothing(self):
        home = a_record()
        with zipfile.ZipFile(backed_up(home)) as zf:
            self.assertNotIn("checkin-draft.json", zf.namelist())

    def test_a_notice_after_the_restore_is_never_one_already_shown(self):
        home = a_record()
        path = backed_up(home)
        left_at_its_question(home)
        with open(os.path.join(home, "checkin-draft.json"), encoding="utf-8") as f:
            shown = json.load(f)["notices"]
        restored(home, path)
        kept = os.path.join(home, "checkin-draft.json")
        self.assertTrue(os.path.exists(kept), "the restore kept no count of the notices shown")
        with open(kept, encoding="utf-8") as f:
            self.assertGreaterEqual(json.load(f)["notices"], shown)


if __name__ == "__main__":
    unittest.main()
