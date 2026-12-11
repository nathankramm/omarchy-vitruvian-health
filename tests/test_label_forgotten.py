"""Round 40, M5 (R24-E9): "once Restore is over, the stored copy goes, and with it the agent's note and labels" was not
true. A label as written ("ALT (Maria Example, born 1990)") was kept whole in index.jsonl, which is append-only, and
a zip or several dropped files keep no stored copy, so the copy's sweep never stripped their archive: the note and
every label stayed in proposals/ and in every backup. The record keeps only the label words it reads now, and every
removed document's archive is stripped a day after its Remove. Every name and value is synthetic."""

import json
import os
import unittest

import helpers
from test_any_zip import make, request
from test_lab_range_data import person, propose
from vitruvian import proposal

NAME = "Maria Example"
NOTE = f"Patient {NAME}, born 03/14/1986; the partner's report."


def index_text(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return f.read()


def archive(home, pid):
    with open(os.path.join(home, "proposals", f"{pid}.json"), encoding="utf-8") as f:
        return json.load(f)


class LabelKeptTest(unittest.TestCase):
    def test_only_the_words_the_record_reads(self):
        self.assertEqual(proposal.label_kept(f"ALT ({NAME}, born 1990)"), "")
        self.assertEqual(proposal.label_kept("DEXA total body fat"), "DEXA")
        self.assertEqual(proposal.label_kept("eGFRcys (cystatin C)"), "cystatin C")

    def test_a_label_never_reaches_the_record(self):
        home = person()
        out, code = propose(home, "<100", label=f"LDL ({NAME}, born 1990)")
        self.assertEqual((code, out.get("saved")), (0, 1), out)
        self.assertNotIn("Maria", index_text(home))


class ZipArchiveTest(unittest.TestCase):
    def test_a_zips_note_and_labels_go_a_day_after_its_remove(self):
        home = person()
        out, code = helpers.run(home, "add", make("labs.zip", {"report.pdf": helpers.TEXT_PDF}))
        self.assertEqual(code, 0, out)
        req = request(home)
        pid = req["request_id"]
        row = {
            "row": 1,
            "page": 1,
            "metric": "ldl_c",
            "label_as_written": f"LDL ({NAME})",
            "value_as_written": "104",
            "unit_as_written": "mg/dL",
            "date_as_written": "2026-10-20",
            "lab_range_as_written": "<100",
        }
        answer = {"format": 1, "request_id": pid, "document": {"sha256": req["document"]["sha256"]}}
        with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
            json.dump({**answer, "rows": [row], "notes": NOTE}, f)
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual((code, out.get("saved")), (0, 1), out)
        self.assertEqual(
            os.listdir(os.path.join(home, "docs")) if os.path.isdir(os.path.join(home, "docs")) else [], []
        )
        self.assertIn(NAME, json.dumps(archive(home, pid)))
        out, code = helpers.run(home, "undo", pid)
        self.assertEqual(code, 0, out)
        # while Restore is offered the archive stays whole
        helpers.run(home, "card", today="2026-10-30")
        self.assertIn(NAME, json.dumps(archive(home, pid)))
        card, _ = helpers.run(home, "card", today="2026-11-01")
        kept = archive(home, pid)
        self.assertTrue(kept.get("forgotten"), kept)
        self.assertNotIn(NAME, json.dumps(kept))
        self.assertNotIn("born", json.dumps(kept))
        self.assertNotIn("Maria", index_text(home))

    def test_a_restored_document_keeps_its_archive(self):
        home = person()
        propose(home, "<100", label=f"LDL ({NAME})")
        pid = request(home)["request_id"]
        helpers.run(home, "undo", pid)
        out, code = helpers.run(home, "restore", pid)
        self.assertEqual(code, 0, out)
        helpers.run(home, "card", today="2026-11-05")
        self.assertIn(NAME, json.dumps(archive(home, pid)))


if __name__ == "__main__":
    unittest.main()
