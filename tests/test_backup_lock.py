"""Round 35, M13 (B-2): a weigh-in or a zoom step during Back up gave a zip whose manifest didn't match its files,
found only on the day of the restore ("damaged"). Back up now holds the record's lock while it writes and reads the
zip back before it says "Saved"; a restore reads the record-before zip back before it replaces anything. Every value is
synthetic."""

import fcntl
import os
import subprocess
import unittest
from unittest import mock

import helpers
from test_backup import a_record, ctx_of
from vitruvian import backup


class LockTest(unittest.TestCase):
    def test_back_up_waits_for_a_write_in_progress(self):
        home = a_record()
        fd = os.open(os.path.join(home, ".lock"), os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        env = helpers.engine_env(home)
        engine = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
        proc = subprocess.Popen([engine, "backup"], env=env, stdout=subprocess.PIPE, text=True)
        # it is seen waiting for the lock, however long a busy machine takes to start it (round 52)
        waits = helpers.waiting_on_lock(os.path.join(home, ".lock"))
        still = proc.poll() is None
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        out, _ = proc.communicate(timeout=120)
        self.assertTrue(waits and still, "Back up wrote while the record was being written")
        self.assertIn("Saved as", out)


class ReadBackTest(unittest.TestCase):
    def test_a_zip_that_doesnt_read_back_is_never_saved(self):
        home = a_record()
        with mock.patch.object(backup, "check", return_value=(None, backup.DAMAGED)):
            got, refused = backup.back_up(ctx_of(home))
        self.assertIsNone(got)
        self.assertEqual(refused, backup.UNREAD)
        self.assertEqual([n for n in os.listdir(backup.folder(ctx_of(home))) if n.endswith(".zip")], [])


if __name__ == "__main__":
    unittest.main()
