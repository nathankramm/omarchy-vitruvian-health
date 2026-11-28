"""Round 35, M11 (G-3, B-4, E-1): Delete everything said "Everything Vitruvian kept is deleted" while full,
unencrypted backups stayed in Documents, one of them Vitruvian's own "before restore" zip. It names every backup it
finds now, and says that anyone with one can read the record. Every value is synthetic."""

import os
import tempfile
import unittest

import helpers
from test_backup import a_record


class NamesBackupsTest(unittest.TestCase):
    def test_every_backup_found_is_named(self):
        home = a_record()
        docs = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        env = {"VITRUVIAN_BACKUP_DIR": docs}
        made, code = helpers.run(home, "backup", env=env)
        self.assertEqual(code, 0, made)
        restored, code = helpers.run(home, "restore-backup", made["path"], "--confirm", "restore", env=env)
        self.assertEqual(code, 0, restored)
        out, code = helpers.run(home, "delete-all", "--confirm", "delete", env=env)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Everything Vitruvian kept is deleted", out["text"])
        for name in sorted(os.listdir(docs)):
            self.assertIn(name, out["text"])
        self.assertIn("Anyone with one can read your record", out["text"])


if __name__ == "__main__":
    unittest.main()
