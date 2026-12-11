"""Round 62, R62-4: a visit note's "father's LDL was 190 mg/dL", sent as LDL-C, was saved as the person's own after
one tap on the date question. A label naming another person waits for a look, alone. Synthetic."""

import json
import os
import unittest

import helpers
from test_add import check, row, start_add, write_proposal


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


class AnotherPersonTest(unittest.TestCase):
    """R62-4: a visit note's "father's LDL was 190 mg/dL" was saved as the person's own LDL after the date question."""

    WORDS = (
        "Father's LDL", "LDL (mother)", "Brother: LDL-C", "Sister LDL", "Parent LDL", "Sibling LDL", "Spouse LDL",
        "Wife LDL", "Husband LDL", "Partner's LDL", "Son LDL", "Daughter LDL", "Child LDL", "Family history: LDL",
        "LDL, parents", "Grandfather's LDL", "Grandson LDL", "Stepmother's LDL",
    )  # fmt: skip

    def test_a_label_naming_another_person_waits_and_says_why(self):
        rows = [row(i + 1, "ldl_c", label, "190", "mg/dL") for i, label in enumerate(self.WORDS)]
        rows.append(row(len(rows) + 1, "ldl_c", "LDL CHOLESTEROL", "131", "mg/dL", date="10/15/2026"))
        home, out = checked(rows)
        held = [r for r in out["rows"] if r["status"] == "check"]
        self.assertEqual(len(held), len(self.WORDS), out["rows"])
        self.assertEqual([e["value"] for e in saved(home)], [131])
        card, _ = helpers.run(home, "card")
        review = card["held"]
        self.assertEqual(len(review["rows"]), len(self.WORDS))
        for r in review["rows"]:
            self.assertIn("another person", r["status_text"])
            self.assertTrue(r["savable"], r)
        # round 64: each waits with its warning, and Keep all, the person's one click, keeps every one as it reads
        self.assertEqual(review["keep_all"], "Keep all")

    def test_a_persons_own_words_are_no_other_person(self):
        from vitruvian import label_names

        for label in (
            "LDL CHOLESTEROL", "Parenteral glucose", "Sonic LDL", "Patient LDL", "Lp(a), childhood risk",
            "Jefferson Lab LDL", "Momentum LDL",
        ):  # fmt: skip
            with self.subTest(label=label):
                self.assertEqual(label_names.another_person(label), "")


if __name__ == "__main__":
    unittest.main()
