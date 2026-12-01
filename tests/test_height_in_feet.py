"""Round 54 (R54-3): a US iPhone writes its owner's height in feet (round 40, G-8: skipped without a word). The rule
that reads it as inches, twelve to the foot, had a mutant and no test. Every export is synthetic."""

import sys
import unittest

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec


class HeightInFeetTest(unittest.TestCase):
    def test_feet_are_read_as_twelve_inches_each(self):
        home = helpers.new_home()
        # the record's own height is 74 in: an export's height is taken only when it agrees
        helpers.write_index(home, scenarios.height_only())
        export = make_zip([rec(HK + "Height", "6.1667", "2026-01-01 07:00:00 -0500", unit="ft")])
        out, _ = helpers.run(home, "import-apple-health", export)
        self.assertEqual((out["added"], out["reasons"]), (1, {}), out)
        got = [e["value"] for e in entries(home, "height") if e["source"] == "apple_health"]
        self.assertEqual(got, [187.961])


if __name__ == "__main__":
    sys.exit(unittest.main())
