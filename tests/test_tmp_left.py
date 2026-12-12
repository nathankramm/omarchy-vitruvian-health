"""Round 66's open item, seen again in round 67's final check: run in the caller's TMPDIR, as tools/mutants.py runs a
suite, the export tests left their scratch folders and pages there (a synthetic "Weight 80 kg" page, an export's PDF
folder). Each module here runs alone under a TMPDIR of its own, which must be empty when it ends."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers  # noqa: F401  (the guard: a run only under a scratch VITRUVIAN_HOME)

# the modules that left something in the caller's TMPDIR (round 66's notes, round 67's check; round 68's mutant runs:
# test_print_offline's print, its page, net log and PDF)
MODULES = ("test_export_left", "test_old_dates", "test_print_offline")


# the run's own data folder, inside its TMPDIR as the test guard asks
HOME = "home"


def left_by(module):
    """What `module` leaves in a TMPDIR of its own, its data folder aside, and the run's output."""
    tmp = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    try:
        env = dict(os.environ, TMPDIR=tmp, VITRUVIAN_HOME=os.path.join(tmp, HOME))
        done = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", module],
            cwd=os.path.dirname(os.path.abspath(__file__)),
            env=env,
            capture_output=True,
            text=True,
        )
        return sorted(set(os.listdir(tmp)) - {HOME}), done
    finally:
        shutil.rmtree(tmp, True)


class LeftTest(unittest.TestCase):
    def test_each_leaves_its_tmpdir_empty(self):
        for module in MODULES:
            with self.subTest(module=module):
                left, done = left_by(module)
                self.assertEqual(done.returncode, 0, done.stderr[-1500:])
                self.assertEqual(left, [], module)


if __name__ == "__main__":
    unittest.main()
