"""The check-in outside the window (round 36, H1): Omarchy unloads the window the moment it hides, and Quickshell kills
the process it started, so the save on close ran from a window that no longer existed and saved nothing. The draft
now lives on disk while the check-in runs, a leave saves it in the engine's own process, and what that save did waits
on disk for the window's next opening. Nothing is ever saved twice under one draft id."""

import json
import os
import unittest

import helpers
import scenarios

WEIGHT = {"readings": ["214.6"], "unit": "lb"}
WAIST = {"readings": ["39.8", "39.9"], "unit": "in"}
SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]


def draft(values, pending=None):
    return {"values": values, "pending": pending or {}, "confirm": [], "sites": SITES, "index": 1}


class DraftTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.one_checkin())

    def verb(self, *args):
        return helpers.run(self.home, *args, check=False)

    def saved_metrics(self):
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            entries = [json.loads(line) for line in f]
        return [e["metric"] for e in entries[len(scenarios.one_checkin()) :]]

    def card(self):
        out, _ = helpers.run(self.home, "card")
        return out

    def test_a_kept_draft_is_on_the_card_and_a_leave_saves_it(self):
        out, _ = self.verb("checkin-draft", "keep", json.dumps({"id": "a1", "draft": draft({"weight": WEIGHT})}))
        self.assertTrue(out["ok"])
        self.assertEqual(self.card()["checkin_draft"]["state"], "open")
        out, _ = self.verb(
            "checkin-draft", "leave", json.dumps({"id": "a1", "draft": draft({"weight": WEIGHT}, {"waist": WAIST})})
        )
        self.assertEqual(sorted(out["saved"]), ["waist", "weight"])
        card = self.card()
        self.assertIsNone(card["checkin_draft"])
        self.assertEqual(card["window_notice"]["text"], "Your check-in so far is saved.")
        self.assertTrue(card["window_notice"]["good"])

    def test_a_window_that_died_with_it_is_left_from_disk_once(self):
        self.verb("checkin-draft", "keep", json.dumps({"id": "b1", "draft": draft({"weight": WEIGHT, "waist": WAIST})}))
        out, _ = self.verb("checkin-draft", "leave", json.dumps({"id": "b1"}))
        self.assertEqual(sorted(out["saved"]), ["waist", "weight"])
        again, _ = self.verb("checkin-draft", "leave", json.dumps({"id": "b1", "draft": draft({"weight": WEIGHT})}))
        self.assertTrue(again.get("skipped"))
        self.assertEqual(sorted(self.saved_metrics()), ["waist", "weight"])
        late, _ = self.verb("checkin-draft", "keep", json.dumps({"id": "b1", "draft": draft({"weight": WEIGHT})}))
        self.assertFalse(late["ok"])

    def test_nothing_saved_keeps_the_draft_for_the_next_check_in(self):
        bad = draft({"weight": {"readings": ["abc"], "unit": "lb"}})
        out, _ = self.verb("checkin-draft", "leave", json.dumps({"id": "c1", "draft": bad}))
        self.assertEqual(out["saved"], [])
        card = self.card()
        kept = card["checkin_draft"] or {}
        self.assertEqual(kept.get("state"), "kept")
        self.assertEqual((kept.get("draft") or {}).get("values"), bad["values"])
        # named with why, as a reading that waits beside a saved one is (round 40, H1)
        self.assertEqual(
            card["window_notice"]["text"],
            'The check-in was not saved. Weight waits for you. "abc" is not a number. Start check-in to confirm or fix '
            "it.",
        )
        self.assertFalse(card["window_notice"]["good"])

    def test_a_typed_reading_that_fails_is_named(self):
        out, _ = self.verb(
            "checkin-draft",
            "leave",
            json.dumps({"id": "d1", "draft": draft({"weight": WEIGHT}, {"waist": {"readings": ["3"], "unit": "in"}})}),
        )
        self.assertEqual(out["saved"], ["weight"])
        # named with why, and kept for Start check-in (round 38, B-6)
        notice = self.card()["window_notice"]
        self.assertTrue(notice["text"].startswith("Your check-in so far is saved. Waist waits for you. Outside "))
        self.assertTrue(notice["text"].endswith(" Start check-in to confirm or fix it."))
        self.assertFalse(notice["good"])

    def test_a_save_in_the_window_lets_its_draft_go(self):
        self.verb("checkin-draft", "keep", json.dumps({"id": "e1", "draft": draft({"weight": WEIGHT})}))
        out, _ = self.verb("checkin-save", json.dumps({"values": {"weight": WEIGHT}, "confirm": [], "draft_id": "e1"}))
        self.assertEqual(out["saved"], ["weight"])
        self.assertIsNone(self.card()["checkin_draft"])
        # and a late leave of the same draft saves nothing more
        self.verb("checkin-draft", "leave", json.dumps({"id": "e1", "draft": draft({"weight": WEIGHT})}))
        self.assertEqual(self.saved_metrics(), ["weight"])

    def test_the_notice_goes_once_shown(self):
        self.verb("checkin-draft", "leave", json.dumps({"id": "f1", "draft": draft({"weight": WEIGHT})}))
        notice = self.card()["window_notice"]
        out, _ = self.verb("checkin-draft", "seen", json.dumps({"notice": notice["id"]}))
        self.assertTrue(out["ok"])
        self.assertIsNone(self.card()["window_notice"])

    def test_a_notice_id_is_never_shown_twice(self):
        self.verb("checkin-draft", "leave", json.dumps({"id": "n1", "draft": draft({"weight": WEIGHT})}))
        first = self.card()["window_notice"]["id"]
        self.verb("checkin-draft", "seen", json.dumps({"notice": first}))
        self.verb("checkin-draft", "leave", json.dumps({"id": "n2", "draft": draft({"waist": WAIST})}))
        self.assertGreater(self.card()["window_notice"]["id"], first)

    def test_an_empty_leave_saves_nothing_and_says_nothing(self):
        out, _ = self.verb("checkin-draft", "leave", json.dumps({"id": "g1", "draft": draft({})}))
        self.assertEqual(out["saved"], [])
        self.assertIsNone(self.card()["window_notice"])
        self.assertEqual(self.saved_metrics(), [])

    def test_delete_everything_takes_the_draft(self):
        self.verb("checkin-draft", "keep", json.dumps({"id": "h1", "draft": draft({"weight": WEIGHT})}))
        self.verb("delete-all", "--confirm", "delete")
        self.assertFalse(os.path.exists(os.path.join(self.home, "checkin-draft.json")))

    def test_the_card_never_makes_the_folder(self):
        home = helpers.new_home()
        out, _ = helpers.run(home, "card")
        self.assertIsNone(out["checkin_draft"])
        self.assertFalse(os.path.exists(home))


if __name__ == "__main__":
    unittest.main()
