"""A value that isn't a number never stops a view (round 28, review B9): a line with "value": "80" was read whole and
broke every card after it. It is skipped as a torn line is, and counted. Every entry is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from vitruvian.store import Store


class ValueTypeTest(unittest.TestCase):
    def test_a_text_value_is_skipped_and_counted(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        bad = helpers.entry("weight", 80.0, scenarios.d(0), "quick", unit="kg")
        bad["value"] = "80"
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(bad) + "\n")
        out, code = helpers.run(home, "card")
        self.assertEqual(code, 0, out)
        entries, skipped = Store(home).read_index()
        self.assertEqual(skipped, 1)
        self.assertNotIn(bad["id"], [e["id"] for e in entries])

    def test_a_void_has_no_value_and_stays(self):
        home = helpers.new_home()
        void = {"id": "01VOID", "void": True, "supersedes": "x", "metric": "weight", "date": "2026-10-30"}
        helpers.write_index(home, [void])
        self.assertEqual(Store(home).read_index(), ([void], 0))


if __name__ == "__main__":
    unittest.main()
