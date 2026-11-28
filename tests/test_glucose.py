"""D153, D163: Fasting glucose only when the document says fasting (the test name or the report's
fasting field), never from the reference range or a guess. A plain glucose is not in the
dictionary (D163): proposal-check refuses it, so it is never stored as fasting."""

import json
import os
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from test_add import by_row, check, row, start_add, typed, write_proposal


def checked(rows):
    home, rid = start_add()
    write_proposal(home, rid, rows)
    out, code = check(home)
    assert code == 0, out
    return home, rid, by_row(out)


def refused(rows, home=None):
    home, rid = start_add(home)
    write_proposal(home, rid, rows)
    out, _ = check(home)
    return out


def review_names(rows):
    """The review card's names, before proposal-check saves the ready rows (D168)."""
    home, rid = start_add()
    write_proposal(home, rid, rows)
    card, _ = helpers.run(home, "card")
    return {r["row"]: r["name"] for r in card["review"]["rows"]}


NOT_FASTING = "is not marked fasting by its name or a fasting field; leave it out"


class GlucoseMappingTest(unittest.TestCase):
    def test_a_plain_glucose_row_is_refused(self):
        """D163: a routine panel's plain "Glucose" is ignored, never stored as fasting."""
        out = refused([row(1, "glucose_fasting", "Glucose", "104", "mg/dL", rng="65-99")])
        self.assertFalse(out["ok"])
        self.assertIn(f"row 1: this glucose {NOT_FASTING}", out["errors"])

    def test_the_old_glucose_id_is_unknown(self):
        out = refused([row(1, "glucose", "GLUCOSE", "104", "mg/dL")])
        self.assertTrue(any('"glucose" is not a dictionary metric id' in e for e in out["errors"]), out["errors"])

    def test_a_cmp_with_fasting_n_is_refused(self):
        out = refused([row(1, "glucose_fasting", "GLUCOSE", "104", "mg/dL", rng="65-99", fasting_as_written="N")])
        self.assertIn(f"row 1: this glucose {NOT_FASTING}", out["errors"])

    def test_glucose_comma_fasting_is_fasting(self):
        rows = [row(1, "glucose_fasting", "Glucose, Fasting", "92", "mg/dL")]
        self.assertEqual(review_names(rows)[1], "Glucose, Fasting · Fasting glucose (the test name says fasting)")
        self.assertEqual(checked(rows)[2][1]["metric"], "glucose_fasting")

    def test_a_cmp_with_fasting_y_is_fasting(self):
        rows = [row(1, "glucose_fasting", "GLUCOSE", "92", "mg/dL", rng="65-99", fasting_as_written="Y")]
        self.assertEqual(review_names(rows)[1], "GLUCOSE · Fasting glucose (the report marks it fasting)")
        self.assertEqual(checked(rows)[2][1]["metric"], "glucose_fasting")

    def test_never_from_the_reference_range(self):
        """A fasting-style range (65-99) says nothing about this sample."""
        out = refused([row(1, "glucose_fasting", "GLUCOSE, SERUM", "92", "mg/dL", rng="65-99 fasting")])
        self.assertIn(f"row 1: this glucose {NOT_FASTING}", out["errors"])

    def test_what_counts_as_fasting(self):
        cases = (
            ("Glucose, non-fasting", None, False),
            ("NONFASTING GLUCOSE", None, False),
            ("FPG", None, True),
            ("Fasting plasma glucose", None, True),
            ("GLUCOSE", "Yes", True),
            ("GLUCOSE", "unknown", False),
        )
        for label, field, fasting in cases:
            with self.subTest(label=label, field=field):
                out = refused([row(1, "glucose_fasting", label, "90", "mg/dL", fasting_as_written=field)])
                self.assertEqual(out["ok"], fasting, out)

    def test_fasting_as_written_must_be_text(self):
        out = refused([row(1, "glucose_fasting", "GLUCOSE", "92", "mg/dL", fasting_as_written=True)])
        self.assertIn("row 1: fasting_as_written must be text or null", out["errors"])

    def test_fasting_glucose_converts(self):
        _, _, rows = checked([row(1, "glucose_fasting", "GLUCOSE", "5.8", "mmol/L", fasting_as_written="Y")])
        self.assertAlmostEqual(rows[1]["value"], oracle.lab_canonical("glucose_fasting", 5.8, "mmol/L"), places=3)

    def test_a_saved_row_keeps_the_fasting_field_as_written(self):
        """The check saves the ready row on its own (D168) with the field as written."""
        home, _, _ = checked([row(1, "glucose_fasting", "GLUCOSE", "92", "mg/dL", fasting_as_written="Y")])
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            saved = [json.loads(line) for line in f if line.strip()]
        self.assertEqual(saved[-1]["metric"], "glucose_fasting")
        self.assertEqual(saved[-1]["orig"].get("fasting"), "Y")


class TypedGlucoseTest(unittest.TestCase):
    """Typed notes follow the same rule."""

    def test_typed_notes(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        request = typed(home, "fasting glucose 92 yesterday, glucose 95 fasted")
        rows = [
            row(1, "glucose_fasting", "fasting glucose", "92", "mg/dL", date="2026-10-29"),
            row(2, "glucose_fasting", "glucose", "95", "mg/dL", date="2026-10-30", fasting_as_written="fasted"),
        ]
        write_proposal(home, request["request_id"], rows)
        out, code = check(home)
        self.assertEqual(code, 0, out)
        self.assertEqual([r["metric"] for r in out["rows"]], ["glucose_fasting", "glucose_fasting"])
        write_proposal(home, request["request_id"], [row(1, "glucose_fasting", "glucose", "110", "mg/dL")])
        out, _ = check(home)
        self.assertIn(f"row 1: this glucose {NOT_FASTING}", out["errors"])


class GlucoseMigrationTest(unittest.TestCase):
    """Already-saved values stay where they are: a plain glucose saved under D153's Glucose stays
    in the file and is never shown or carried (D163); an old fasting glucose stays."""

    def test_saved_values_stay(self):
        home = helpers.new_home()
        old = helpers.entry(
            "glucose_fasting",
            104.0,
            "2026-09-14",
            source="document",
            unit="mg/dL",
            orig={"value": "104", "unit": "mg/dL", "label": "GLUCOSE"},
        )
        plain = helpers.entry(
            "glucose",
            131.0,
            "2026-10-14",
            source="document",
            unit="mg/dL",
            orig={"value": "131", "unit": "mg/dL", "label": "GLUCOSE", "fasting": "N"},
        )
        helpers.write_index(home, scenarios.height_only() + [old, plain])
        path = os.path.join(home, "index.jsonl")
        with open(path, "rb") as f:
            before = f.read()
        card, _ = helpers.run(home, "card")
        helpers.run(home, "plan-brief")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), before)
        labs = {r["id"]: r for r in card["health"]["labs"]}
        self.assertEqual(
            (labs["glucose_fasting"]["label"], labs["glucose_fasting"]["text"]), ("Fasting glucose", "104 mg/dL")
        )
        self.assertNotIn("glucose", labs)
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            brief = json.load(f)
        # the brief's id is a hash of it, whose hex digits can spell any number (round 29: this one held "131")
        brief.pop("brief_id")
        self.assertNotIn("131", json.dumps(brief, ensure_ascii=False))


class GlucoseDefinitionsTest(unittest.TestCase):
    def test_definitions_has_only_fasting(self):
        card, _ = helpers.run(helpers.new_home(), "card")
        rows = {r["id"]: r for g in card["reference"]["groups"] for r in g["rows"]}
        self.assertTrue(rows["glucose_fasting"]["line"].startswith("Fasting glucose · "))
        self.assertIn("the report says", rows["glucose_fasting"]["what"])
        self.assertNotIn("glucose", rows)

    def test_the_aliases(self):
        from vitruvian import dictionary

        self.assertEqual(
            dictionary.get("glucose_fasting")["aliases"],
            ["glucose, fasting", "fasting glucose", "fasting plasma glucose", "fpg"],
        )
        self.assertIsNone(dictionary.get("glucose"))


if __name__ == "__main__":
    unittest.main()
