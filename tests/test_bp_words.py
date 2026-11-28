"""Definitions say how a blood-pressure stop lifts (round 30, A-7): "until a lower reading is entered" was round 25's
rule; since round 29 one lower reading is not enough, and the readings after it make a 7-day average on 3 days or
more."""

import json
import unittest

import helpers


class WordsTest(unittest.TestCase):
    def test_no_lower_reading_lifts_it(self):
        with open(f"{helpers.REPO}/data/sources.json", encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        self.assertNotIn("until a lower reading", text)
        self.assertIn("7-day average", text)


if __name__ == "__main__":
    unittest.main()
