"""What Vitruvian asks for and keeps (D192, 2026-11-09). It asks for no name, address or ID number.
A street address or an ID number typed into Your setup, Your details or Or type it never reaches the
record or the brief, even when the agent copies one into a label. A name is a word like any other: one
typed into a free-text box stays, and a document stays as it was added, so the window says what
Vitruvian asks for, never that it keeps no name."""

import json
import os
import unittest

import helpers
import scenarios
from test_add import row, typed, write_proposal
from test_coach import HOME_GYM, profile_save

NAME = "Pat Example"
TYPED = (
    f"{NAME}, 41 Quarry Lane, Wren Harbor, ME 04011, SSN 123-45-6789, MRN 00412345, member XQZ884210337, "
    "(207) 555-0142, pat.example@example.com"
)
# what identifies the person in TYPED, and must never be kept: the town stays (D122)
NEVER = ("Quarry", "04011", "123-45-6789", "00412345", "884210337", "555-0142", "example.com")


def text_of(home, name):
    path = os.path.join(home, name)
    with open(path, encoding="utf-8") as f:
        return f.read()


def kept(test, text, where):
    for token in NEVER:
        test.assertNotIn(token, text, f"{token} in {where}")


class SetupTest(unittest.TestCase):
    """Every free-text box of Your setup, the town or gym line included."""

    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, scenarios.mockup())
        setup = json.loads(json.dumps(HOME_GYM))
        setup["where"]["place"] = "41 Quarry Lane, Wren Harbor, ME 04011"
        setup["limits"] = "Left shoulder hurts pressing overhead. " + TYPED
        setup["experience"]["note"] = "Enjoys rowing. SSN 123-45-6789, MRN 00412345, (207) 555-0142"
        setup["equipment"]["other"] = {"text": "landmine, member XQZ884210337, pat.example@example.com"}
        cls.out, code = profile_save(cls.home, setup)
        assert code == 0, cls.out
        out, code = helpers.run(cls.home, "plan-brief")
        assert code == 0, out

    def test_the_setup_keeps_none_of_it(self):
        kept(self, text_of(self.home, "training-profile.json"), "training-profile.json")

    def test_the_brief_holds_none_of_it(self):
        kept(self, text_of(self.home, "plan-brief.json"), "plan-brief.json")

    def test_the_rest_stays_as_typed(self):
        brief = json.loads(text_of(self.home, "plan-brief.json"))
        self.assertEqual(brief["town"], "Wren Harbor, ME")
        self.assertIn("Left shoulder hurts pressing overhead.", brief["training_profile"]["limits"])
        self.assertIn("landmine", brief["other_equipment"])

    def test_the_form_says_what_it_left_out(self):
        self.assertIn("An address was left out of", self.out["dropped"])
        self.assertIn(
            "An ID number was left out of Limits and Experience note and Other equipment.", self.out["dropped"]
        )

    def test_a_name_is_a_word_like_any_other_and_stays(self):
        """Why the window says "asks for": no rule tells a name from any other word."""
        self.assertIn(NAME, text_of(self.home, "plan-brief.json"))


class NumbersTest(unittest.TestCase):
    """Health text keeps its numbers: only an ID's or a phone's shape is taken out."""

    def test_health_numbers_stay(self):
        from vitruvian import identity

        for text in (
            "BP 128/82, 8,881 steps, 2026-10-30, 10000 steps",
            "kettlebells 18 26 35 44",
            "dumbbells 5–120 lb",
            "a 5 min walk",
        ):
            self.assertEqual(identity.numbers_out(text), text, text)

    def test_each_shape_goes(self):
        from vitruvian import identity

        for text in ("123-45-6789", "MRN 00412345", "A1234567", "(207) 555-0142", "207.555.0142", "+1 207 555 0142"):
            self.assertFalse(identity.has_number(identity.numbers_out(text)), text)
            self.assertTrue(identity.has_number(text), text)


class DetailsTest(unittest.TestCase):
    """Your details holds a height and a birth year, and nothing typed beside them."""

    def test_only_a_year_is_kept(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        for bad in (TYPED, NAME, "123-45-6789"):
            out, code = helpers.run(home, "details-save", json.dumps({"birth_year": bad}))
            self.assertNotEqual(code, 0, out)
        out, code = helpers.run(home, "details-save", json.dumps({"birth_year": 1988, "name": NAME, "address": TYPED}))
        details = json.loads(text_of(home, "details.json")) if code == 0 else {}
        self.assertLessEqual(set(details), {"format", "birth_year", "saved_at"}, out)
        self.assertNotIn(NAME, json.dumps(details))


class TypedNoteTest(unittest.TestCase):
    """Or type it: the note is a document, kept as typed for the agent to read; the record keeps only the
    values the check passed, and never an address or an ID number the agent copied."""

    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, scenarios.mockup())
        request = typed(cls.home, f"{TYPED}. BP 128/82 this morning")
        cls.document = request["document"]["path"]
        label = "BP (MRN 00412345, 41 Quarry Lane, pat.example@example.com, 207-555-0199)"
        rows = [
            row(1, "bp_systolic", label, "128", "mmHg", date="2026-10-30", rng="SSN 123-45-6789"),
            row(2, "bp_diastolic", label, "82", "mmHg", date="2026-10-30"),
        ]
        write_proposal(cls.home, request["request_id"], rows)
        cls.out, code = helpers.run(cls.home, "proposal-check")
        assert code == 0, cls.out
        out, code = profile_save(cls.home, HOME_GYM)
        assert code == 0, out
        out, code = helpers.run(cls.home, "plan-brief")
        assert code == 0, out

    def test_both_values_are_saved(self):
        """Round 25: a "range" with words in it waits in Review, its range left out; the other saves."""
        self.assertEqual((self.out["saved"], self.out["waiting"]), (1, 1))

    def test_the_record_keeps_none_of_it(self):
        kept(self, text_of(self.home, "index.jsonl"), "index.jsonl")

    def test_the_brief_holds_none_of_it(self):
        kept(self, text_of(self.home, "plan-brief.json"), "plan-brief.json")

    def test_the_review_rows_show_none_of_it(self):
        kept(self, json.dumps(self.out["rows"]), "the checked rows")

    def test_the_note_itself_is_a_document_kept_as_typed(self):
        """Why the window doesn't say Vitruvian keeps no name: a document stays as it was added."""
        with open(self.document, encoding="utf-8") as f:
            self.assertIn(TYPED, f.read())


class WindowTest(unittest.TestCase):
    """The window says it once, in Add a document, and claims what is true."""

    def qml(self, *parts):
        with open(os.path.join(helpers.REPO, "qml", *parts), encoding="utf-8") as f:
            return f.read()

    def test_add_a_document_says_what_vitruvian_asks_for(self):
        """The paragraph is the engine's since round 69, with the agent by name: Add a document paints it."""
        out, _ = helpers.run(helpers.new_home(), "readers")
        out.setdefault("privacy", "")
        self.assertIn("Vitruvian asks for no name, address or ID numbers.", out["privacy"])
        self.assertIn(
            "A document sent to Claude is different: Claude reads all of it, including your name", out["privacy"]
        )
        self.assertNotIn("keeps no name", out["privacy"])
        # from what `readers` said, which the window keeps (round 79)
        self.assertIn('readonly property string privacy: root.given.privacy || ""', self.qml("views", "AddPicker.qml"))

    def test_it_is_said_nowhere_else_in_the_window(self):
        found = []
        for folder in (("",), ("views",)):
            base = os.path.join(helpers.REPO, "qml", *folder)
            for name in sorted(os.listdir(base)):
                if name.endswith(".qml") and "asks for no name" in self.qml(*folder, name):
                    found.append(name)
        self.assertEqual(found, [])
        engine = os.path.join(helpers.ENGINE_ROOT, "python", "vitruvian")
        said = []
        for name in sorted(os.listdir(engine)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(engine, name), encoding="utf-8") as f:
                if "asks for no name" in f.read():
                    said.append(name)
        self.assertEqual(said, ["consent.py"])


class OnboardingTest(unittest.TestCase):
    def test_onboarding_claims_no_more_than_is_true(self):
        """The export's values reach the agent through Make a plan: they don't all stay on this computer."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Onboarding.qml"), encoding="utf-8") as f:
            self.assertNotIn("Everything stays on this computer", f.read())


class RecordsClaimTest(unittest.TestCase):
    def test_records_claims_no_more_than_is_true(self):
        """Round 30, E5: "Everything stays in one folder on this computer" sat above Copy for your agent and Save PDF,
        which take the record elsewhere. Vitruvian keeps its record there; it says only that."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("Everything stays", text)
        self.assertIn("Vitruvian keeps your record in one folder on this computer", text)


if __name__ == "__main__":
    unittest.main()
