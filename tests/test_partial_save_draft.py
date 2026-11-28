"""Round 38, B-8 (by reading): the check-in's draft on disk was let go only when every site saved. A save that wrote
the waist and not the weight, then a window closed before its answer, left the draft open with both, and the next
opening left it again: the waist saved twice. The sites a save wrote leave the draft now. Every record is synthetic."""

import json
import os
import unittest

import helpers

WAIST = {"readings": ["34", "34"], "unit": "in"}
WEIGHT = {"readings": ["191"], "unit": "lb"}
SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]


class PartlySavedTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        height = helpers.entry("height", 180, "2026-10-01")
        helpers.write_index(self.home, [height, helpers.entry("weight", 80, "2026-10-01", unit="kg")])

    def metrics(self):
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            return [json.loads(line)["metric"] for line in f][2:]

    def test_a_close_after_a_partial_save_never_saves_a_site_twice(self):
        values = {"weight": WEIGHT, "waist": WAIST}
        draft = {"values": values, "pending": {}, "confirm": [], "sites": SITES, "index": 1, "typed": ["", ""]}
        helpers.run(self.home, "checkin-draft", "keep", json.dumps({"id": "p1", "draft": draft}))
        out, _ = helpers.run(self.home, "checkin-save", json.dumps({"values": values, "confirm": [], "draft_id": "p1"}))
        self.assertEqual((out["saved"], out["results"]["weight"]["status"]), (["waist"], "confirm"))
        card, _ = helpers.run(self.home, "card")
        self.assertEqual(sorted(card["checkin_draft"]["draft"]["values"]), ["weight"])
        # the window closed before the answer: its next opening leaves the draft on disk
        out, _ = helpers.run(self.home, "checkin-draft", "leave", json.dumps({"id": "p1"}))
        self.assertEqual(out["saved"], [])
        self.assertEqual(self.metrics(), ["waist"])


if __name__ == "__main__":
    unittest.main()
