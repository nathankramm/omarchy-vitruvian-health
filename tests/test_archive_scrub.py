"""An archived proposal keeps no ID, phone or address form (round 24, E9). When a document's values are saved or
discarded, the agent's proposal is kept in proposals/ for Records, and it kept each label and the agent's note as the
document wrote them: a patient ID in a label stayed in the folder, though nothing else Vitruvian keeps holds one. The
archive takes them out as the scrub does. Every value is synthetic."""

import json
import os
import unittest

from test_add import check, row, start_add, write_proposal
from vitruvian import jobs

# a ULID with a run of digits, as about one in ten of the engine's ids are: the scrub took it for an ID number
DIGITS_ID = "01JC9123456789ABCDEFGHJKMN"


class ArchiveTest(unittest.TestCase):
    def test_the_archive_holds_no_id(self):
        home, rid = start_add()
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL MRN 55123456", "104", "mg/dL")]
        write_proposal(home, rid, rows, notes="Patient ID 98765432 at the top.")
        out, code = check(home)
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        for number in ("55123456", "98765432"):
            self.assertNotIn(number, text)
        self.assertIn("LDL-CHOLESTEROL", text)

    def test_no_field_of_the_archive_holds_one(self):
        """Round 35, E-5: the kind, a date, a range, a page and a key of the agent's own kept their ID forms."""
        home, rid = start_add()
        rows = [
            row(
                1,
                "ldl_c",
                "LDL-CHOLESTEROL",
                "104",
                "mg/dL",
                date="2026-10-14 (acct 00998877, jane@example.com)",
                rng="0-99 mg/dL member ID ABC-123-456",
                page="p1 SSN 123-45-6789",
                patient="Jane Q Public, 512-555-1234",
            )
        ]
        write_proposal(home, rid, rows, document={"sha256": "x", "kind": "lab report, MRN 00123456, 12 Oak Street"})
        out, code = check(home)
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "proposals", f"{rid}.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        gone = ("00998877", "jane@", "ABC-123-456", "123-45-6789", "Jane Q Public", "555-1234", "00123456", "Oak")
        for typed in gone:
            with self.subTest(typed=typed):
                self.assertNotIn(typed, text)
        for kept in ("104", "mg/dL", "2026-10-14", "0-99", "lab report"):
            self.assertIn(kept, text)


class OwnStringsTest(unittest.TestCase):
    """Round 54, R54-4: the scrub emptied Vitruvian's own strings in the archive, the Add's id when it held a run of
    digits and the document's hash nearly always. They are kept whole where the proposal gives them as the request
    does; anything else the agent writes there is scrubbed as before."""

    def archived(self, rid=None, sha=None):
        """An Add whose one row saves itself; the archive proposal-check writes, and the request's id and hash."""
        home, own = start_add()
        if rid:
            for name in ("request.json", jobs.NAME_FILE):
                path = os.path.join(home, name)
                with open(path, encoding="utf-8") as f:
                    obj = json.load(f)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump({**obj, "request_id": rid}, f)
            own = rid
        with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
            own_sha = json.load(f)["document"]["sha256"]
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL")]
        write_proposal(home, own, rows, document={"sha256": sha or own_sha, "kind": "lab report"})
        out, code = check(home)
        self.assertEqual((code, out.get("saved")), (0, 1), out)
        with open(os.path.join(home, "proposals", f"{own}.json"), encoding="utf-8") as f:
            return json.load(f)["proposal"], own, own_sha

    def test_the_adds_id_and_its_documents_hash_are_kept(self):
        kept, rid, sha = self.archived(rid=DIGITS_ID)
        self.assertEqual((kept.get("request_id"), kept.get("document", {}).get("sha256")), (rid, sha))

    def test_a_hash_that_isnt_the_documents_is_scrubbed(self):
        kept, _, sha = self.archived(sha="lab MRN 55123456")
        self.assertNotIn("55123456", json.dumps(kept))
        self.assertNotEqual(kept.get("document", {}).get("sha256"), sha)


if __name__ == "__main__":
    unittest.main()
