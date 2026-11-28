"""Round 35, B-9: the backup zip and its folder are synced to the disk before the zip is named, as every file the
record writes is (round 33, B-8). Every value is synthetic."""

import os
import unittest
from unittest import mock

from test_backup import a_record, ctx_of
from vitruvian import backup


class SyncedTest(unittest.TestCase):
    def test_the_zip_and_its_folder_reach_the_disk(self):
        home = a_record()
        target = os.path.join(backup.folder(ctx_of(home)), "x.zip")
        with mock.patch("os.fsync", wraps=os.fsync) as synced:
            backup.write_zip(ctx_of(home).store, target, ctx_of(home).now)
        self.assertGreaterEqual(synced.call_count, 2)


if __name__ == "__main__":
    unittest.main()
