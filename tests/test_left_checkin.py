"""Round 38, B-6 and G-7: leaving a check-in saved the waist and dropped a typed weight that needed confirming (or a
mistyped reading), under "Your check-in so far is saved. Weight was not saved." with no reason, painted as good news.
What still waits is kept for Start check-in now, named with why. Every record is synthetic."""

import json
import os
import unittest

import helpers
from vitruvian import checkin_draft


class LeftCheckInTest(unittest.TestCase):
    SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]

    def setUp(self):
        self.home = helpers.new_home()
        height = helpers.entry("height", 180, "2026-10-01")
        helpers.write_index(self.home, [height, helpers.entry("weight", 80, "2026-10-01", unit="kg")])

    def leave(self, draft_id, values, pending, confirm=(), sites=None):
        draft = {
            "values": values,
            "pending": pending,
            "confirm": list(confirm),
            "sites": sites or self.SITES,
            "index": 0,
            "skipped": {},
            "returnTo": -1,
            "needThird": False,
            "typed": [next(iter(pending.values()))["readings"][0]] if pending else [""],
        }
        out, code = helpers.run(self.home, "checkin-draft", "leave", json.dumps({"id": draft_id, "draft": draft}))
        self.assertEqual(code, 0, out)
        return out

    def metrics(self):
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            return [json.loads(line)["metric"] for line in f][2:]

    def test_a_reading_to_confirm_waits_with_why(self):
        waist = {"waist": {"readings": ["34", "34"], "unit": "in"}}
        out = self.leave("y-1", waist, {"weight": {"readings": ["191"], "unit": "lb"}})
        self.assertEqual(out["saved"], ["waist"])
        card, _ = helpers.run(self.home, "card")
        notice = card["window_notice"]
        self.assertEqual(
            notice["text"],
            "Your check-in so far is saved. Weight waits for you. Last reading was 176.4 lb on Oct 1. Start check-in "
            "to confirm or fix it.",
        )
        self.assertFalse(notice["good"])
        kept = card["checkin_draft"]
        self.assertEqual(kept["state"], "kept")
        self.assertEqual([s["id"] for s in kept["draft"]["sites"]], ["weight"])
        self.assertEqual(kept["draft"]["pending"], {"weight": {"readings": ["191"], "unit": "lb"}})
        self.assertEqual(kept["draft"]["values"], {})
        # Start check-in continues it: confirmed, the weight saves, and the waist is never saved twice
        again = kept["draft"]
        answer = helpers.answers(again["pending"], ["weight"])
        out = self.leave("y-2", again["values"], again["pending"], confirm=answer, sites=again["sites"])
        self.assertEqual(out["saved"], ["weight"])
        self.assertEqual(sorted(self.metrics()), ["waist", "weight"])

    def test_a_mistyped_reading_waits_with_why(self):
        out = self.leave(
            "z-1", {"weight": {"readings": ["176"], "unit": "lb"}}, {"waist": {"readings": ["3"], "unit": "in"}}
        )
        self.assertEqual(out["saved"], ["weight"])
        card, _ = helpers.run(self.home, "card")
        self.assertIn("Waist waits for you. Outside ", card["window_notice"]["text"])
        self.assertIn("check the unit and the reading.", card["window_notice"]["text"])
        self.assertEqual([s["id"] for s in card["checkin_draft"]["draft"]["sites"]], ["waist"])
        self.assertEqual(card["checkin_draft"]["draft"]["index"], 0)

    def test_it_reopens_at_the_site_it_was_on(self):
        sites = [{"id": "weight"}, {"id": "waist"}, {"id": "hips"}]
        draft = {"sites": sites, "index": 2, "values": {"weight": 1, "waist": 2}, "typed": ["40"], "skipped": {}}
        kept = checkin_draft.without(draft, ["weight"])
        self.assertEqual(
            ([s["id"] for s in kept["sites"]], kept["index"], kept["typed"]), (["waist", "hips"], 1, ["40"])
        )
        kept = checkin_draft.without({**draft, "index": 0}, ["weight"])
        self.assertEqual((kept["index"], kept["typed"]), (0, [""]))


if __name__ == "__main__":
    unittest.main()
