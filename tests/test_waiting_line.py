"""Round 63, item H: Records said only "A document has values to check in Review.", never which. The document whose
values wait has its own line, first in its group, "3 to check" with its name; since round 64 (D497) Keep all and View
sit beside its Remove and the values beneath it, and the line says what saved ("1 saved, 2 to check"). Once nothing
waits it reads as any document's line. Synthetic documents (round 62's photo), each value flagged."""

import os
import unittest

import helpers
from test_add import check, row, write_proposal
from test_only_flagged import PHOTO, ROWS, TEXT, added

PHOTO_NAME = os.path.basename(PHOTO)
# a value waits only when something about it is flagged (round 64): here, the agent was unsure of each
FLAGGED = [dict(r, unsure=True) for r in ROWS]


class WaitingLineTest(unittest.TestCase):
    def setUp(self):
        self.home, self.rid, _ = added(PHOTO)
        write_proposal(self.home, self.rid, FLAGGED)
        out, code = check(self.home)
        self.assertEqual((code, out["saved"]), (0, 0), out)

    def card(self):
        card, code = helpers.run(self.home, "card")
        self.assertEqual(code, 0, card)
        return card

    def lines(self, card=None):
        groups = (card or self.card())["records"]["groups"]
        return [ln for g in groups for ln in g["lines"] if ln["proposal"] == self.rid]

    def only_line(self):
        """The document's one line: never its own line beside the waiting one (a failure, not an unpacking error)."""
        lines = self.lines()
        self.assertEqual(len(lines), 1, lines)
        return lines[0]

    def test_the_waiting_document_has_its_own_line_first_in_its_group(self):
        card = self.card()
        group = next(g for g in card["records"]["groups"] if self.lines({"records": {"groups": [g]}}))
        first = group["lines"][0]
        shown = (first["proposal"], first["what"], first["name"], first["waiting"], first["remove"])
        self.assertEqual(shown, (self.rid, "3 to check", PHOTO_NAME, True, True))
        self.assertNotEqual(first["date"], "")
        self.assertEqual(first["remove_ask"], "Remove 3 values?")

    def test_the_generic_line_is_gone(self):
        self.assertNotIn("pending", self.card()["records"])

    def test_it_comes_before_a_document_already_saved(self):
        home, rid, _ = added(TEXT)
        write_proposal(home, rid, ROWS)
        out, code = check(home)
        self.assertEqual((code, out["saved"]), (0, 3), out)
        out, code = helpers.run(home, "add", PHOTO)
        self.assertEqual(code, 0, out)
        write_proposal(
            home, out["request_id"], [row(1, "ldl_c", "LDL-CHOLESTEROL", "98", "mg/dL", date="10/20/2026", unsure=True)]
        )
        out, code = check(home)
        self.assertEqual((code, out["waiting"]), (0, 1), out)
        card, _ = helpers.run(home, "card")
        (group,) = [g for g in card["records"]["groups"] if g["id"] == "labs"]
        self.assertEqual(
            [(ln["what"], ln["waiting"]) for ln in group["lines"]], [("1 to check", True), ("3 values", False)]
        )

    def test_a_value_kept_leaves_the_rest_to_check(self):
        out, code = helpers.run(self.home, "approve", self.rid, "1")
        self.assertEqual(code, 0, out)
        line = self.only_line()
        self.assertEqual((line["what"], line["waiting"]), ("1 saved, 2 to check", True))
        self.assertEqual(line["remove_ask"], "Remove 3 values?")

    def test_once_every_value_is_kept_it_reads_as_any_line(self):
        out, code = helpers.run(self.home, "approve", self.rid, "1", "2", "3")
        self.assertEqual(code, 0, out)
        line = self.only_line()
        self.assertFalse(line["waiting"])
        self.assertNotIn("to check", line["what"])
        self.assertTrue(line["remove"])

    def test_remove_discards_what_waits(self):
        out, code = helpers.run(self.home, "undo", self.rid)
        self.assertEqual(code, 0, out)
        card = self.card()
        self.assertIsNone(card["held"])
        self.assertFalse([ln for g in card["records"]["groups"] for ln in g["lines"] if ln.get("waiting")])

    def test_a_typed_note_waiting_says_no_file_name(self):
        home = helpers.new_home()
        helpers.write_index(home, [helpers.entry("height", 180.0, "2026-04-01", "onboarding")])
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL, HDL 52 mg/dL")
        self.assertEqual(code, 0, out)
        rows = [dict(r, unsure=True) for r in ROWS[:2]]
        write_proposal(home, out["request_id"], rows)
        out, code = check(home)
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        waiting = [ln for g in card["records"]["groups"] for ln in g["lines"] if ln.get("waiting")]
        self.assertEqual([(ln["what"], ln["name"]) for ln in waiting], [("2 to check", "")])


class RecordsPaintsItTest(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(helpers.REPO, "qml", *name.split("/")), encoding="utf-8") as f:
            return f.read()

    def test_keep_all_and_view_sit_beside_remove(self):
        qml = self.read("views/Records.qml")
        remove = qml.index('objectName: "records-remove"')
        for name, does in (
            ("records-keep-all", "heldHere.keepAll()"),
            ("records-view", "root.view(entry.modelData.proposal)"),
        ):
            at = qml.index(f'objectName: "{name}"')
            self.assertLess(at, remove, name)
            self.assertIn(does, qml[at:remove])
        self.assertIn("entry.modelData.waiting === true", qml)
        self.assertNotIn('go("review")', qml)

    def test_the_generic_line_is_gone(self):
        self.assertNotIn("A document has values to check in Review.", self.read("views/Records.qml"))

    def test_a_read_with_rows_waiting_opens_on_records(self):
        panel = self.read("Panel.qml")
        at = panel.index("function finishJob(kind)")
        self.assertIn('root.go("records");', panel[at : panel.index("\n    }\n", at)])
        self.assertNotIn('"review"', panel)


if __name__ == "__main__":
    unittest.main()
