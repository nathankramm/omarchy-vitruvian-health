"""Round 35, D1-8 and D2-2 (R27-D7): an app's name went whole into each imported value's key and source name, so a
61 KB export from an app with a 200,000-letter name added 80 MB to the append-only index, which no Remove can shrink.
A source's name is kept to 80 characters, as a file's is. Every export is synthetic."""

import os
import unittest

import helpers
import scenarios
from test_apple_health import HK, make_zip, rec, run_import


class SourceNameTest(unittest.TestCase):
    def test_a_long_app_name_is_cut(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        name = "Scale " + "x" * 200_000
        lines = [
            rec(HK + "BodyMass", 200 + d, f"2026-10-{d:02d} 07:00:00 -0500", unit="lb", source=name) for d in (1, 2)
        ]
        out, code = run_import(home, make_zip(lines))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["added"], 2, out)
        self.assertLess(os.path.getsize(os.path.join(home, "index.jsonl")), 20_000)

    def test_a_short_name_is_kept_as_it_was(self):
        from vitruvian import imports

        self.assertEqual(imports.source_name("Withings Body+"), "Withings Body+")
        self.assertEqual(len(imports.source_name("x" * 500)), imports.MAX_SOURCE)
        self.assertEqual(imports.source_name(None), "")


if __name__ == "__main__":
    unittest.main()
