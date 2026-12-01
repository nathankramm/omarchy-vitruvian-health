"""Round 54 (R54-3): a reading carried from an earlier day keeps that day however it is fixed (round 44, F7). The
tests fixed it once. Fixed to another reading that waits, left again and continued a second time, it kept its day
only by the rule no test held: the second check-in would have filed it under the first's day. Every record is
synthetic."""

import json
import sys
import unittest

import helpers
from test_fixed_later_round44 import FIXED, SITES, continued, left_on_oct_15, waist_days

STILL_WRONG = {"waist": {"readings": ["20", "20"], "unit": "cm"}}


class ContinuedTwiceTest(unittest.TestCase):
    def test_fixed_left_again_and_continued_it_keeps_its_first_day(self):
        home = left_on_oct_15()
        continued(home)
        d2 = {"values": {}, "pending": STILL_WRONG, "confirm": [], "sites": SITES, "index": 0, "typed": ["20", "20"]}
        out, code = helpers.run(
            home, "checkin-draft", "leave", json.dumps({"id": "D2", "draft": d2}), today="2026-11-20"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("Waist waits for you", out["notice"]["text"])
        card, _ = helpers.run(home, "card", today="2026-11-25")
        d3 = {**card["checkin_draft"]["draft"], "id": "D3", "pending": {}}
        out, code = helpers.run(
            home, "checkin-draft", "keep", json.dumps({"id": "D3", "draft": d3}), today="2026-11-25"
        )
        self.assertEqual(code, 0, out)
        payload = {"values": FIXED, "confirm": [], "draft_id": "D3"}
        out, code = helpers.run(home, "checkin-save", json.dumps(payload), today="2026-11-25")
        self.assertEqual((code, out["saved"], out["date"]), (0, ["waist"], "2026-10-15"), out)
        self.assertEqual(waist_days(home), [(91.0, "2026-10-15")])


if __name__ == "__main__":
    sys.exit(unittest.main())
