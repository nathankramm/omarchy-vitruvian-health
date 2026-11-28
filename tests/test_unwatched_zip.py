"""A zip's files stay for an agent Vitruvian can't watch (round 30, M15). With Codex and a 40-file zip, the files were
deleted at 11 minutes and "didn't answer" was shown, and then 12 values saved from a half-read zip. For an agent whose
run can't be watched the files stay until it answers, Discard, or the next Add. Every file is synthetic."""

import os
import time
import unittest

import helpers
from test_any_zip import PDF, make, scratch_folders
from test_zip_skips import home


class UnwatchedTest(unittest.TestCase):
    def test_the_files_stay_past_the_wait(self):
        h = home()
        env = {"VITRUVIAN_AGENT_FILE": os.path.join(helpers.FIXTURES, "agent-codex")}
        out, code = helpers.run(h, "add", make("labs.zip", {"lab.pdf": PDF}), env=env)
        self.assertEqual(code, 0, out)
        old = time.time() - 11 * 60
        os.utime(os.path.join(h, "request.json"), (old, old))
        helpers.run(h, "card", env=env)
        self.assertEqual(len(scratch_folders(h)), 1)


if __name__ == "__main__":
    unittest.main()
