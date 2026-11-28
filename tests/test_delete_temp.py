"""Delete everything takes an interrupted Add's half-written copy too (round 30, M17). A kill mid-copy left a 307 MB
docs/<sha>.pdf.tmp-… that Delete everything called "1 other file". Inside Vitruvian's own folders a temp file of one of
its own names goes, and the stored-copy sweep takes one a day old."""

import os
import time
import unittest

import helpers
from test_delete_own import SHA, busy_home, delete, put

TEMP = f"docs/{SHA}.pdf.tmp-4242-0123abcd"


class DeleteTest(unittest.TestCase):
    def test_a_half_written_copy_goes(self):
        home = busy_home()
        put(home, TEMP)
        put(home, "plans/2026-11-01.json.tmp-7-deadbeef", "{}")
        out, code = delete(home)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(home, TEMP)))
        self.assertFalse(os.path.exists(home))

    def test_someone_elses_file_stays(self):
        home = busy_home()
        theirs = put(home, "docs/thesis.txt.tmp-1-0123abcd")
        delete(home)
        self.assertTrue(os.path.exists(theirs))


class SweepTest(unittest.TestCase):
    def test_a_day_old_half_copy_goes(self):
        home = busy_home()
        old = put(home, TEMP)
        fresh = put(home, f"docs/{'b' * 64}.pdf.tmp-1-89abcdef")
        day_ago = time.time() - 2 * 24 * 3600
        os.utime(old, (day_ago, day_ago))
        helpers.run(home, "card")
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.exists(fresh))


if __name__ == "__main__":
    unittest.main()
