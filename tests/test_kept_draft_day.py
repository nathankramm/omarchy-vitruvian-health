"""Round 40, M3 (R38-B-2's fix covered only the same draft id): a waist kept on Oct 15, waiting for its confirmation,
was continued by Start check-in weeks later under a new id with no day, so closing the window saved it as that day's.
A reading carried from an earlier day's draft keeps its own day now, by a leave or by the window's own save, confirmed
or fixed (round 44, F7); a reading typed in the later check-in takes the later day. Every record is synthetic."""

import json
import os
import unittest

import helpers

SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]
# 40 in after 90 cm two weeks before: the change check asks for it to be confirmed
WAIST = {"readings": ["40", "40"], "unit": "in"}
WEIGHT = {"readings": ["176"], "unit": "lb"}


def draft(values, pending, confirm=()):
    return {
        "values": values,
        "pending": pending,
        "confirm": list(confirm),
        "sites": SITES,
        "index": 1,
        "skipped": {},
        "returnTo": -1,
        "needThird": False,
        "typed": ["", ""],
    }


class KeptDraftDayTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(
            self.home,
            [
                helpers.entry("height", 180, "2026-10-01"),
                helpers.entry("weight", 80, "2026-10-01", unit="kg"),
                helpers.entry("waist", 90, "2026-10-01"),
            ],
        )
        # Oct 15: the waist is left at its question, kept for Start check-in
        out = self.verb("leave", "o1", draft({}, {"waist": WAIST}), today="2026-10-15")
        self.assertEqual(out["saved"], [])
        card, _ = helpers.run(self.home, "card", today="2026-10-15")
        self.assertEqual(card["checkin_draft"]["state"], "kept")
        self.assertIn("Waist waits for you. Last reading was ", card["window_notice"]["text"])

    def verb(self, how, draft_id, body, today):
        out, code = helpers.run(
            self.home, "checkin-draft", how, json.dumps({"id": draft_id, "draft": body}), today=today
        )
        self.assertEqual(code, 0, out)
        return out

    def saved(self):
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            entries = [json.loads(line) for line in f][3:]
        return {e["metric"]: e["date"][:10] for e in entries}

    def continued(self):
        """Nov 20: Start check-in continues the kept draft under a new id, as the window does."""
        card, _ = helpers.run(self.home, "card", today="2026-11-20")
        kept = card["checkin_draft"]["draft"]
        self.verb("keep", "n1", draft(kept["values"], kept["pending"]), today="2026-11-20")

    def test_a_close_saves_the_kept_waist_under_its_own_day(self):
        self.continued()
        waist = helpers.answers({"waist": WAIST}, ["waist"], "2026-10-15")
        self.verb("leave", "n1", draft({"waist": WAIST}, {"weight": WEIGHT}, confirm=waist), today="2026-11-20")
        self.assertEqual(self.saved(), {"waist": "2026-10-15", "weight": "2026-11-20"})

    def test_the_windows_own_save_keeps_it_too(self):
        self.continued()
        waist = helpers.answers({"waist": WAIST}, ["waist"], "2026-10-15")
        payload = {"values": {"waist": WAIST, "weight": WEIGHT}, "confirm": waist, "draft_id": "n1"}
        out, code = helpers.run(self.home, "checkin-save", json.dumps(payload), today="2026-11-20")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(out["saved"]), ["waist", "weight"])
        self.assertEqual(self.saved(), {"waist": "2026-10-15", "weight": "2026-11-20"})
        card, _ = helpers.run(self.home, "card", today="2026-11-20")
        self.assertIsNone(card["checkin_draft"])

    def test_the_kept_waist_alone_keeps_its_day(self):
        # round 42, B2: confirmed days later with Enter, Enter and Esc, the one reading the save held was dated today
        self.continued()
        waist = helpers.answers({"waist": WAIST}, ["waist"], "2026-10-15")
        dry = {"dry_run": True, "values": {"waist": WAIST}, "confirm": [], "draft_id": "n1"}
        out, _ = helpers.run(self.home, "checkin-save", json.dumps(dry), today="2026-11-20")
        # asked about the day it was taken, so the answer is for that day
        self.assertEqual((out["date"], out["results"]["waist"]["status"]), ("2026-10-15", "confirm"), out)
        payload = {"values": {"waist": WAIST}, "confirm": waist, "draft_id": "n1"}
        out, code = helpers.run(self.home, "checkin-save", json.dumps(payload), today="2026-11-20")
        self.assertEqual((code, out["saved"]), (0, ["waist"]), out)
        self.assertEqual(self.saved(), {"waist": "2026-10-15"})

    def test_an_answer_for_today_keeps_nothing_of_another_day(self):
        self.continued()
        today = helpers.answers({"waist": WAIST}, ["waist"], "2026-11-20")
        payload = {"values": {"waist": WAIST}, "confirm": today, "draft_id": "n1"}
        out, _ = helpers.run(self.home, "checkin-save", json.dumps(payload), today="2026-11-20")
        self.assertEqual(out["saved"], [])

    def test_a_window_left_open_past_midnight_dates_as_its_leave_does(self):
        # kept on Nov 24 under its own id, saved by the window on Nov 26: the leave would date it Nov 24
        self.verb("keep", "w1", draft({"weight": WEIGHT}, {}), today="2026-11-24")
        payload = {"values": {"weight": WEIGHT}, "confirm": [], "draft_id": "w1"}
        out, _ = helpers.run(self.home, "checkin-save", json.dumps(payload), today="2026-11-26")
        self.assertEqual(out["saved"], ["weight"], out)
        self.assertEqual(self.saved()["weight"], "2026-11-24")

    def test_a_waist_fixed_later_keeps_its_day(self):
        # round 44, F7: fixed on Nov 20, the waist taken on Oct 15 is still Oct 15's, and the window says so
        self.continued()
        card, _ = helpers.run(self.home, "card", today="2026-11-20")
        self.assertEqual(card["checkin_draft"]["taken_on"], {"waist": "Taken on Oct 15: it is saved under that day."})
        again = {"readings": ["35.5", "35.5"], "unit": "in"}
        self.verb("leave", "n1", draft({"waist": again}, {}), today="2026-11-20")
        self.assertEqual(self.saved(), {"waist": "2026-10-15"})


if __name__ == "__main__":
    unittest.main()
