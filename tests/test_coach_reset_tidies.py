"""Round 54 (R54-3): Make a plan gives its agent a folder of its own to work in, named in request.json. Stop waiting
for this plan (coach-reset) takes the request and the folder with it; nothing looked for the folder, so a reset could
leave one behind each time. Every record is synthetic."""

import os
import sys
import unittest

import helpers
from test_coach import read
from test_job_states import ready_home


class ResetTidiesTest(unittest.TestCase):
    def test_start_over_takes_the_jobs_own_folder(self):
        home = ready_home()
        workspace = read(home, "request.json")["workspace"]
        self.assertTrue(os.path.isdir(workspace), workspace)
        self.assertTrue(os.path.realpath(workspace).startswith(os.path.realpath(home) + os.sep), workspace)
        out, code = helpers.run(home, "coach-reset")
        self.assertEqual((code, out), (0, {"ok": True}))
        self.assertFalse(os.path.exists(workspace), "the plan's own folder was left behind")


if __name__ == "__main__":
    sys.exit(unittest.main())
