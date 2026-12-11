"""Round 63, item H: Records said only "A document has values to check in Review.", never which. The document waiting in
Review has its own line, first in its group, "3 to confirm" with its name, Review beside Remove; once every value is
confirmed it reads as any document's line. Synthetic documents (round 62's photo)."""

import os
import unittest

import helpers
from test_add import check, row, write_proposal
from test_risky_reads import PHOTO, ROWS, TEXT, added

PHOTO_NAME = os.path.basename(PHOTO)


class WaitingLineTest(unittest.TestCase):
    def setUp(self):
        self.home, self.rid, _ = added(PHOTO)
        write_proposal(self.home, self.rid, ROWS)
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
        shown = (first["proposal"], first["what"], first["name"], first["review"], first["remove"])
        self.assertEqual(shown, (self.rid, "3 to confirm", PHOTO_NAME, True, True))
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
        write_proposal(home, out["request_id"], [row(1, "ldl_c", "LDL-CHOLESTEROL", "98", "mg/dL", date="10/20/2026")])
        out, code = check(home)
        self.assertEqual((code, out["waiting"]), (0, 1), out)
        card, _ = helpers.run(home, "card")
        (group,) = [g for g in card["records"]["groups"] if g["id"] == "labs"]
        self.assertEqual(
            [(ln["what"], ln["review"]) for ln in group["lines"]], [("1 to confirm", True), ("3 values", False)]
        )

    def test_a_value_confirmed_leaves_the_rest_to_confirm(self):
        out, code = helpers.run(self.home, "approve", self.rid, "1")
        self.assertEqual(code, 0, out)
        line = self.only_line()
        self.assertEqual((line["what"], line["review"]), ("2 to confirm", True))
        self.assertEqual(line["remove_ask"], "Remove 3 values?")

    def test_once_every_value_is_confirmed_it_reads_as_any_line(self):
        out, code = helpers.run(self.home, "approve", self.rid, "1", "2", "3", "--all")
        self.assertEqual(code, 0, out)
        line = self.only_line()
        self.assertFalse(line["review"])
        self.assertNotIn("to confirm", line["what"])
        self.assertTrue(line["remove"])

    def test_remove_discards_what_waits(self):
        out, code = helpers.run(self.home, "undo", self.rid)
        self.assertEqual(code, 0, out)
        card = self.card()
        self.assertIsNone(card["review"])
        self.assertFalse([ln for g in card["records"]["groups"] for ln in g["lines"] if ln.get("review")])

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
        waiting = [ln for g in card["records"]["groups"] for ln in g["lines"] if ln.get("review")]
        self.assertEqual([(ln["what"], ln["name"]) for ln in waiting], [("2 to confirm", "")])


class RecordsPaintsItTest(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(helpers.REPO, "qml", *name.split("/")), encoding="utf-8") as f:
            return f.read()

    def test_review_sits_beside_remove_and_opens_review(self):
        qml = self.read("views/Records.qml")
        at = qml.index('objectName: "records-review"')
        self.assertLess(at, qml.index('objectName: "records-remove"'))
        self.assertIn('root.host.go("review")', qml[at : at + 600])
        self.assertIn("entry.modelData.review === true", qml[at : at + 600])

    def test_the_generic_line_is_gone(self):
        self.assertNotIn("A document has values to check in Review.", self.read("views/Records.qml"))

    def test_a_read_with_rows_waiting_opens_on_review(self):
        self.assertIn('root.go(card.review !== null ? "review" : "records")', self.read("Panel.qml"))


if __name__ == "__main__":
    unittest.main()
