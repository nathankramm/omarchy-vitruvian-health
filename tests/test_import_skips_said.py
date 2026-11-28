"""An import that skips values says so (round 30, M14). An Apple weight in stone gave "Nothing new: everything … was
already in your record": the values were skipped for their unit, never saved. The message names how many and why.
Every export is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_apple_health import HK, make_zip, rec, run_import


def message(home):
    with open(os.path.join(home, "status.json"), encoding="utf-8") as f:
        return json.load(f)["message"]


class SkipsTest(unittest.TestCase):
    def test_a_weight_in_stone_is_named_skipped(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        z = make_zip([rec(HK + "BodyMass", "14", "2026-10-21 07:00:00 -0500", unit="st", source="Scale")])
        out, code = run_import(home, z)
        self.assertEqual(code, 0, out)
        said = message(home)
        self.assertIn("1 value in export.zip was skipped (unit st)", said)
        self.assertNotIn("already in your record", said)


if __name__ == "__main__":
    unittest.main()
