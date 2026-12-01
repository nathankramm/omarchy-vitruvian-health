"""Round 54 (R54-3): an import that ignored its Stop passed every test. import-stop ends a job that is still reading
after three seconds, and writes the same line for it, so the record read the same either way. A stopped import ends
itself: it answers on its own output and leaves with its own exit code. Every export is synthetic, and every process
here is the test's own."""

import json
import os
import subprocess
import sys
import time
import unittest

import helpers
import scenarios
from test_import_stop import ENGINE, _env, long_export
from vitruvian import cli, verbs_add


def going(home, seconds=30):
    """True once the import in `home` says how far it has read."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with open(os.path.join(home, "status.json"), encoding="utf-8") as f:
                if (json.load(f).get("progress") or 0) > 0:
                    return True
        except (OSError, ValueError):
            pass
        time.sleep(0.02)
    return False


class HeardTest(unittest.TestCase):
    def test_a_stopped_import_ends_itself(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        job = subprocess.Popen([ENGINE, "import-apple-health", long_export()], env=_env(home), stdout=subprocess.PIPE)
        self.addCleanup(job.wait)
        self.addCleanup(job.kill)
        self.assertTrue(going(home), "the import never got going")
        out, _ = helpers.run(home, "import-stop")
        self.assertTrue(out["stopped"], out)
        printed, _ = job.communicate(timeout=60)
        # ended outright, a job prints nothing and its exit is the signal's
        self.assertEqual(job.returncode, cli.EXIT_REFUSED, "the import was ended: it never heard the Stop")
        self.assertEqual(json.loads(printed)["error"], verbs_add.STOPPED_BY_YOU)


if __name__ == "__main__":
    sys.exit(unittest.main())
