"""D168: when a proposal passes proposal-check, its ready rows save themselves; held and
duplicate rows wait in the review; a banner says what was added, with Undo."""

import json
import os
import unittest

import helpers
import scenarios
from test_add import LIPIDS, check, row, start_add, write_proposal

HELD = row(7, "ldl_c", "LDL", "2.7", "mg/dL")


def saved(home, pid):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]
    return [e for e in entries if e.get("proposal") == pid]


def card(home):
    return helpers.run(home, "card")[0]


class AutosaveTest(unittest.TestCase):
    def test_ok_rows_save_themselves(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS)
        out, code = check(home)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 5, 0), out)
        mine = saved(home, rid)
        self.assertEqual(sorted(e["row"] for e in mine), [1, 2, 3, 4, 5])
        self.assertEqual({e["approved_via"] for e in mine}, {"auto"})
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            archive = json.load(f)
        self.assertEqual((archive["action"], sorted(archive["entries"])), ("approved", sorted(e["id"] for e in mine)))
        c = card(home)
        self.assertIsNone(c["held"])
        self.assertEqual(c["intake"]["text"], "Added 5 values from your Oct 14 lab report")
        self.assertEqual(c["intake"]["proposal"], rid)

    def test_held_rows_wait_and_the_rest_is_saved(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS + [HELD])
        out, _ = check(home)
        self.assertEqual((out["saved"], out["waiting"]), (5, 1))
        self.assertTrue(os.path.exists(os.path.join(home, "proposal.json")))
        c = card(home)
        self.assertEqual([r["row"] for r in c["held"]["rows"]], [7])
        self.assertEqual([r["status"] for r in c["held"]["rows"]], ["held"])
        self.assertIn({"text": "1 value to check", "attention": True}, c["quick"]["lines"])
        self.assertEqual(c["intake"]["text"], "Added 5 values from your Oct 14 lab report · 1 to check")

    def test_a_second_check_saves_nothing_twice(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS + [HELD])
        check(home)
        out, _ = check(home)
        self.assertEqual((out["saved"], out["waiting"]), (0, 1))
        self.assertEqual(len(saved(home, rid)), 5)

    def test_a_saved_row_rewritten_never_saves_twice(self):
        """The agent can rewrite its proposal and check again: the row it changed waits in Review
        beside the held one (D183), and nothing saves on its own."""
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS + [HELD])
        check(home)
        write_proposal(home, rid, [{**LIPIDS[0], "value_as_written": "181"}] + LIPIDS[1:] + [HELD])
        out, code = check(home)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 0, 2), out)
        self.assertEqual(len(saved(home, rid)), 5)

    def test_a_duplicate_waits_for_nothing(self):
        """U13: alone it holds no review open, which blocked Make a plan until Discard (M-92)."""
        home = helpers.new_home()
        ldl = helpers.entry(
            "ldl_c", 104, "2026-10-14", "document", unit="mg/dL", doc={"sha256": "o", "name": "old.pdf"}
        )
        helpers.write_index(home, scenarios.height_only() + [ldl])
        home, rid = start_add(home)
        write_proposal(home, rid, LIPIDS[:2])
        out, _ = check(home)
        self.assertEqual((out["saved"], out["waiting"]), (1, 0))
        self.assertIsNone(card(home)["held"])

    def test_the_held_row_approved_later_joins_the_document(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS + [HELD])
        check(home)
        helpers.run(home, "fix-row", rid, "7", "107", "mg/dL")
        out, code = helpers.run(home, "approve", rid, "7", "--via", "window")
        self.assertEqual((code, out["approved"]), (0, 1), out)
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["entries"]), 6)
        # Undo withdraws the document: the saved rows and the approved one
        out, _ = helpers.run(home, "undo", rid)
        self.assertEqual(out["undone"], 6)
        c = card(home)
        self.assertEqual((c["health"]["labs"], c["intake"]), ([], None))

    def test_format_errors_save_nothing(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS + [row(8, "sodium", "SODIUM", "140", "mmol/L")])
        out, code = check(home)
        self.assertEqual(code, 1)
        self.assertNotIn("saved", out)
        self.assertEqual(saved(home, rid), [])

    def test_an_empty_proposal_keeps_nothing_found(self):
        home, rid = start_add()
        write_proposal(home, rid, [])
        out, code = check(home)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 0, 0))
        # round 64: nothing waits; the banner says so, with no Undo, and the reply is archived at once
        c = card(home)
        self.assertIsNone(c["held"])
        self.assertEqual(
            (c["intake"] or {}).get("text"), "Nothing Vitruvian tracks was found in synthetic-lab-report.txt."
        )
        self.assertEqual((c["intake"]["undo"], c["intake"]["ask"]), ("", ""))
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))


class BannerTest(unittest.TestCase):
    def saved_lab(self):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS[:1])
        check(home)
        return home, rid

    def test_one_value_and_the_kinds(self):
        home, _ = self.saved_lab()
        self.assertEqual(card(home)["intake"]["text"], "Added 1 value from your Oct 14 lab report")
        home, rid = start_add()
        write_proposal(
            home, rid, [row(1, "bp_systolic", "BP", "128", "mmHg"), row(2, "bp_diastolic", "BP", "82", "mmHg")]
        )
        check(home)
        self.assertEqual(card(home)["intake"]["text"], "Added 2 values from your Oct 14 visit note")

    def test_dismiss_hides_it(self):
        home, _ = self.saved_lab()
        helpers.run(home, "intake-dismiss")
        self.assertIsNone(card(home)["intake"])

    def test_the_next_document_replaces_it(self):
        home, rid = self.saved_lab()
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(home)["intake"])

    def test_undo_takes_it_away(self):
        home, rid = self.saved_lab()
        helpers.run(home, "undo", rid)
        self.assertIsNone(card(home)["intake"])
        self.assertFalse(os.path.exists(os.path.join(home, "intake.json")))


class WindowTest(unittest.TestCase):
    def test_the_banner_and_the_route_after_an_add(self):
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            panel = f.read()
        # round 18: the banner sits on Records, beside the document it is about
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            records = f.read()
        # round 25 (review B3): Undo asks first, then removes as Records' Remove does
        self.assertIn('onClicked: root.ask(root.card.intake.proposal, "banner")', records)
        self.assertIn("onClicked: root.remove(root.card.intake.proposal)", records)
        self.assertIn('root.host.run(["intake-dismiss"], null)', records)
        # round 64: what waits is on its document's line in Records
        at = panel.index("function finishJob(kind)")
        self.assertIn('root.go("records");', panel[at : panel.index("\n    }\n", at)])
        with open(os.path.join(helpers.REPO, "qml", "Engine.qml"), encoding="utf-8") as f:
            self.assertIn('"proposal-check.json", "checkin-draft.json"]', f.read())

    def test_the_skill_says_what_was_saved(self):
        with open(
            os.path.join(helpers.REPO, "agents", "skills", "vitruvian-intake", "SKILL.md"), encoding="utf-8"
        ) as f:
            skill = f.read()
        self.assertIn("Vitruvian saves every ready row at once", skill)
        self.assertIn("`saved`", skill)


if __name__ == "__main__":
    unittest.main()
