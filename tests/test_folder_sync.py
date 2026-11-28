"""A write lasts a power cut (round 33, B-8): each file is written to a temp file, synced and renamed into place, and
the rename is the folder's, so the folder is synced after it. Every value is synthetic."""

import os
import stat
import unittest
from unittest import mock

import helpers
from vitruvian.store import Store


class SyncTest(unittest.TestCase):
    def test_the_folder_is_synced_after_the_rename(self):
        home = helpers.new_home()
        synced, real = [], os.fsync

        def fsync(fd):
            synced.append(stat.S_ISDIR(os.fstat(fd).st_mode))
            real(fd)

        with mock.patch("os.fsync", fsync):
            Store(home).write_json("details.json", {"birth_year": 1986})
        # the file first, then its folder
        self.assertEqual(synced, [False, True])


if __name__ == "__main__":
    unittest.main()
