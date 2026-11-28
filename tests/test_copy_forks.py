"""Copy for your agent comes back at once when wl-copy forks (round 30, M22). wl-copy 2.3.0 forks a child that keeps
serving the clipboard with stderr still on Vitruvian's pipe, so the copy waited 30 s and then reported an engine bug,
"Restarting won't fix it", though the record had been copied. Its output is not read now, only its exit code."""

import os
import tempfile
import time
import unittest

import helpers
from test_export import env, sample_home

FORKS = os.path.join(helpers.FIXTURES, "fake-wl-copy-forks")


class ForksTest(unittest.TestCase):
    def test_it_comes_back_at_once(self):
        home = sample_home()
        clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
        started = time.monotonic()
        out, code = helpers.run(home, "export-copy", env=env(VITRUVIAN_WL_COPY=FORKS, VITRUVIAN_CLIP_FILE=clip))
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual((code, out.get("copied")), (0, True), out)


if __name__ == "__main__":
    unittest.main()
