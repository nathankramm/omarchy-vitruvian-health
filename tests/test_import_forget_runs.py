"""Round 54 (R54-3): two rules of an import run's own line that no test held. forget asked "does any import still
have values" where it meant this run's, and nothing tried it with a path for a run's id (round 28, review B10).
Every export is synthetic."""

import os
import sys
import unittest

import helpers
import scenarios
import test_apple_health as ah
from test_import_remove import hr, runs


class ForgetOneRunTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(20, 60)]))
        self.first = runs(self.home)[0]["proposal"]

    def test_a_removed_run_is_forgotten_while_another_still_counts(self):
        helpers.run(self.home, "import-apple-health", ah.make_zip([hr(23, 64)]))
        helpers.run(self.home, "undo", self.first)
        out, code = helpers.run(self.home, "forget", self.first, check=False)
        self.assertEqual((code, out.get("forgotten")), (0, 1), out)
        self.assertFalse(os.path.exists(os.path.join(self.home, "imports", f"{self.first}.json")))

    def test_a_path_is_never_a_run(self):
        kept = os.path.join(self.home, "status.json")
        self.assertTrue(os.path.exists(kept))
        for verb in ("forget", "undo"):
            out, code = helpers.run(self.home, verb, "../status", check=False)
            self.assertEqual(code, 1, (verb, out))
            self.assertTrue(os.path.exists(kept), f"{verb} took a path for a run's id")


if __name__ == "__main__":
    sys.exit(unittest.main())
