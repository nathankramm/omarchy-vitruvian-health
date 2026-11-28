"""Round 38, D1-5 (R27-D7's "one bad value fails the import"): one control character, or a bare "&", in a value an app
wrote into Apple Health stopped expat, and with it the whole import. Each is read as a space or as "&" now, and the
rest of the export imports. Every export is synthetic."""

import unittest

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import

WEIGH_IN = rec(HK + "BodyMass", "200", "2026-10-20 07:00:00 -0500", unit="lb", source="Scale")
RESTING = rec(HK + "RestingHeartRate", "58", "2026-10-21 07:00:00 -0500", unit="count/min", source="Watch")


class BadCharactersTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_control_character_in_a_name_imports(self):
        path = make_zip([WEIGH_IN.replace("Scale", "Sc\x01ale"), RESTING])
        out, code = helpers.run(self.home, "import-apple-health", path, check=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(entries(self.home, "weight")), 1)
        self.assertEqual(len(entries(self.home, "resting_hr")), 1)

    def test_a_bare_ampersand_imports(self):
        path = make_zip([WEIGH_IN.replace("Scale", "Tom & Jerry Scale"), RESTING])
        out, code = helpers.run(self.home, "import-apple-health", path, check=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["added"], 2, out)

    def test_an_escaped_ampersand_stays_one(self):
        out, _ = run_import(self.home, make_zip([WEIGH_IN.replace("Scale", "Tom &amp; Jerry"), RESTING]))
        self.assertEqual(out["added"], 2, out)


if __name__ == "__main__":
    unittest.main()
