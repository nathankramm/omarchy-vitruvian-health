"""Round 62, R62-7: an agent's notes or label holding a patient's details (an MRN, an address, a birth date, a name)
were kept word for word in proposal-check.json, and Review painted the name and birth date. All synthetic."""

import json
import os
import unittest

import helpers
from test_add import check, row, start_add, write_proposal
from vitruvian import identity


def checked(rows, **top):
    home, rid = start_add()
    write_proposal(home, rid, rows, **top)
    out, code = check(home)
    assert code == 0, out
    return home, out


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


def status(out):
    return {r["row"]: r["status"] for r in out["rows"]}


PATIENT = (
    "Visit note for Marcus D. Ellery, DOB 03/15/1984, seen by Helena Voss, MD. MRN PHF-20488317, member ID "
    "XKQ-559201-07. Lives at 1846 Cottonwood Trail. Phone (701) 555-0142. Patient: Marcus Ellery. Date of birth: "
    "March 15, 1984. Name: Marcus Ellery. Mr. Ellery reported fatigue. Father's LDL was 190 mg/dL, left out."
)
SECRETS = ("Marcus", "Ellery", "03/15/1984", "March 15, 1984", "20488317", "559201", "Cottonwood", "555-0142")


class PatientDetailsTest(unittest.TestCase):
    """R62-7: an agent's notes or label with the patient's details, kept word for word in proposal-check.json, and the
    name and birth date painted in Review."""

    def test_proposal_check_keeps_none_and_review_shows_none(self):
        rows = [
            # unsure, so it waits and Review paints its label
            row(
                1,
                "ldl_c",
                "LDL (Patient: Marcus Ellery, DOB 03/15/1984, MRN PHF-20488317)",
                "131",
                "mg/dL",
                unsure=True,
            ),
            row(2, "hba1c", "A1c", "5.9", "%", unsure=True),
        ]
        home, out = checked(rows, notes=PATIENT)
        with open(os.path.join(home, "proposal-check.json"), encoding="utf-8") as f:
            stamp = f.read()
        self.assertIn('"review"', stamp)
        card, _ = helpers.run(home, "card")
        shown = json.dumps(card["review"], ensure_ascii=False)
        for secret in SECRETS:
            with self.subTest(secret=secret):
                self.assertNotIn(secret, stamp)
                self.assertNotIn(secret, shown)
        # what is left of the note still reads
        self.assertIn("seen by Helena Voss, MD", card["review"]["notes"])

    def test_the_scrub_by_its_forms(self):
        for text, gone in (
            ("DOB: 3/15/84 and LDL 131", "3/15/84"),
            ("D.O.B. 1984-03-15", "1984-03-15"),
            ("Born on 15 March 1984.", "15 March 1984"),
            ("Patient name: Jane Q Public", "Jane Q Public"),
            ("Pt: Jane Public", "Jane Public"),
            ("Ms. Jane Public", "Jane Public"),
            ("for Jane Q. Public today", "Jane Q. Public"),
        ):
            with self.subTest(text=text):
                self.assertNotIn(gone, identity.person_out(text))
        for text in ("LDL 131 mg/dL on 10/14/2026", "Test name: Glucose", "Hernia patient: 50 lb limit", "HDL 52"):
            with self.subTest(text=text):
                self.assertEqual(identity.person_out(text), text)


if __name__ == "__main__":
    unittest.main()
