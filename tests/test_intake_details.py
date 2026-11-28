"""A new height asks first, the check-in confirms what it stores, and the intake's holes close (U11–U13)."""

import json
import os
import unittest

import helpers
import scenarios
from scenarios import d
from test_add import LAB, by_row, check, row, start_add, write_proposal
from test_apple_health import HK, make_zip, rec, run_import
from test_coach import text_of
from vitruvian import parse, proposal
from vitruvian.store import Store

DAY = "10/14/2026"


def rows_of(home, metric):
    return [e for e in Store(home).read_index()[0] if e["metric"] == metric]


def add_home(entries=None):
    home = helpers.new_home()
    helpers.write_index(home, entries if entries is not None else scenarios.height_only())
    return start_add(home)


class DocumentHeightTest(unittest.TestCase):
    """U11: a document's height rewrites every ideal, so a different one takes one tap (Q18)."""

    def checked(self, value, unit="in", entries=None):
        home, rid = add_home(entries)
        write_proposal(home, rid, [row(1, "height", "Height", value, unit)])
        return home, check(home)[0]

    def test_a_different_height_waits_to_be_confirmed(self):
        home, out = self.checked("70")
        got = by_row(out)[1]
        self.assertEqual((got["status"], got["reason"]), ("check", "Height: check it was read right."))
        self.assertEqual(out["saved"], 0)
        self.assertEqual(len(rows_of(home, "height")), 1)

    def test_the_same_height_passes(self):
        current = scenarios.height_only()[0]["value"]
        _, out = self.checked(f"{current:g}", "cm")
        self.assertNotEqual(by_row(out)[1]["status"], "check")

    def test_a_rounding_apart_is_the_same_height(self):
        """188 cm from a report is 6′2″ on the tape: it must not ask."""
        _, out = self.checked("188", "cm")
        self.assertEqual(by_row(out)[1]["status"], "ok")

    def test_the_first_height_passes(self):
        _, out = self.checked("74", entries=[helpers.entry("weight", 90.0, d(1), source="quick", unit="kg")])
        self.assertEqual(by_row(out)[1]["status"], "ok")

    def test_a_fixed_height_is_the_users_own(self):
        """Fix is the user saying what it reads: it asks nothing twice."""
        home, rid = add_home()
        write_proposal(home, rid, [row(1, "height", "Height", "70", "in")])
        check(home)
        out, code = helpers.run(home, "fix-row", rid, "1", "71", "in")
        self.assertEqual(code, 0, out)
        self.assertNotEqual(by_row(check(home)[0])[1]["reason"], proposal.NEW_HEIGHT)


class ExportHeightTest(unittest.TestCase):
    """U11: an export's different height is skipped and counted, never saved."""

    def imported(self, entries, inches):
        home = helpers.new_home()
        helpers.write_index(home, entries)
        cm = inches * 2.54
        z = make_zip([rec(f"{HK}Height", cm, "2026-10-20 08:00:00 -0500", unit="cm")])
        out, code = run_import(home, z)
        self.assertEqual(code, 0, out)
        return home, out

    def test_a_different_height_is_skipped_and_counted(self):
        home, out = self.imported(scenarios.height_only(), 60)
        self.assertEqual(len(rows_of(home, "height")), 1)
        self.assertEqual(out["reasons"], {"a height that differs from yours": 1})
        self.assertEqual(out["skipped"], 1)

    def test_the_line_says_it_beside_what_was_added(self):
        """Round 35, G-6: the phone's 177.8 cm against onboarding's 5'11" said only "Imported 249 new values"."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        z = make_zip(
            [
                rec(f"{HK}Height", 60 * 2.54, "2026-10-20 08:00:00 -0500", unit="cm"),
                rec(f"{HK}BodyMass", 187, "2026-10-21 07:00:00 -0500", unit="lb", source="Scale"),
            ]
        )
        out, code = run_import(home, z)
        self.assertEqual((code, out["added"]), (0, 1), out)
        with open(os.path.join(home, "status.json"), encoding="utf-8") as f:
            said = json.load(f)["message"]
        self.assertEqual(said, "Imported 1 new value · its height differs from yours and was left out")

    def test_the_same_height_goes_through(self):
        current = scenarios.height_only()[0]["value"]
        home, _ = self.imported(scenarios.height_only(), current / 2.54)
        self.assertEqual(len(rows_of(home, "height")), 2)

    def test_a_first_height_saves(self):
        home, _ = self.imported([helpers.entry("weight", 90.0, d(1), source="quick", unit="kg")], 74)
        self.assertEqual(len(rows_of(home, "height")), 1)


class ConfirmationTest(unittest.TestCase):
    """U12: the check-in confirmed 30.3 in, then every surface showed 30.2 in (M-91)."""

    def test_it_confirms_the_stored_value(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        payload = {"values": {"waist": {"readings": ["30.2", "30.3"], "unit": "in"}}}
        out, code = helpers.run(home, "checkin-save", json.dumps(payload))
        self.assertEqual(code, 0, out)
        said = out["results"]["waist"]["text"]
        card, _ = helpers.run(home, "card")
        shown = next(r for r in card["body"]["tape"] if r["id"] == "waist")["you"]
        self.assertEqual(said, shown)


class CommaTest(unittest.TestCase):
    """U12: under metric "10,500 steps" was 10.5, and saved (M-96)."""

    def test_a_comma_before_three_digits_holds(self):
        self.assertIsNone(parse.number("10,500", "metric"))
        self.assertIsNone(parse.number("1,234,567", "metric"))

    def test_a_decimal_comma_still_reads(self):
        self.assertEqual(parse.number("36,3", "metric"), (36.3, None))
        self.assertEqual(parse.number("1,25", "metric"), (1.25, None))

    def test_us_thousands_are_as_they_were(self):
        self.assertEqual(parse.number("10,500", "us"), (10500.0, None))

    def test_a_document_row_holds_and_saves_nothing(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "steps", "Steps", "10,500", "steps")])
        out, _ = helpers.run(home, "--units", "metric", "proposal-check")
        self.assertEqual(by_row(out)[1]["status"], "held")
        self.assertEqual(rows_of(home, "steps"), [])


class DuplicateTest(unittest.TestCase):
    """U13: a duplicate compares within documents, and alone it closes the review (M-92)."""

    def bp_home(self):
        systolic = helpers.entry("bp_systolic", 128, "2026-10-14", "apple_health", unit="mmHg", key="s|1|c")
        return scenarios.height_only() + [systolic]

    def test_a_clinic_reading_matching_a_home_cuff_is_its_own_reading(self):
        home, rid = add_home(self.bp_home())
        write_proposal(home, rid, [row(1, "bp_systolic", "Systolic", "128", "mmHg")])
        self.assertEqual(by_row(check(home)[0])[1]["status"], "ok")

    def test_a_document_read_twice_is_a_duplicate(self):
        doc = helpers.entry("ldl_c", 104, "2026-10-14", "document", unit="mg/dL")
        home, rid = add_home(scenarios.height_only() + [doc])
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "104", "mg/dL")])
        self.assertEqual(by_row(check(home)[0])[1]["status"], "duplicate")

    def test_a_duplicates_only_review_closes_itself(self):
        doc = helpers.entry("ldl_c", 104, "2026-10-14", "document", unit="mg/dL")
        home, rid = add_home(scenarios.height_only() + [doc])
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "104", "mg/dL")])
        out = check(home)[0]
        self.assertEqual((out["saved"], out["waiting"]), (0, 0))
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        card, _ = helpers.run(home, "card")
        self.assertIsNone(card["review"])


class ReadAgainTest(unittest.TestCase):
    """U13: the same document read twice saved a different reading, and it became current (M-93)."""

    def read_twice(self, first_value, second_value, second_date=DAY):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", first_value, "mg/dL")])
        self.assertEqual(check(home)[1], 0)
        out, code = helpers.run(home, "add", LAB)
        self.assertEqual(code, 0, out)
        write_proposal(home, out["request_id"], [row(1, "ldl_c", "LDL", second_value, "mg/dL", date=second_date)])
        return home, check(home)[0]

    def test_a_different_value_waits(self):
        _, out = self.read_twice("104", "140")
        got = by_row(out)[1]
        self.assertEqual((got["status"], got["reason"]), ("check", proposal.READ_DIFFERENTLY))

    def test_the_same_value_is_a_duplicate(self):
        _, out = self.read_twice("104", "104")
        self.assertEqual(by_row(out)[1]["status"], "duplicate")

    def test_another_day_of_that_document_is_a_new_reading(self):
        _, out = self.read_twice("104", "108", "10/15/2026")
        self.assertNotEqual(by_row(out)[1]["reason"], proposal.READ_DIFFERENTLY)

    def test_a_proposal_read_once_never_holds_itself(self):
        """Its own saved rows are in the record when the card reads it again."""
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "104", "mg/dL"), row(2, "hdl_c", "HDL", "bad", "mg/dL")])
        check(home)
        card, _ = helpers.run(home, "card")
        self.assertNotIn(proposal.READ_DIFFERENTLY, json.dumps(card["review"]))

    def test_its_own_saved_row_holds_no_other(self):
        """Two LDLs on one day in one document: the first saved, the second waits for its own reason."""
        before = helpers.entry("ldl_c", 100.0, d(200), source="document", unit="mg/dL")
        home, rid = add_home(scenarios.height_only() + [before])
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "104", "mg/dL"), row(2, "ldl_c", "LDL", "400", "mg/dL")])
        first = by_row(check(home)[0])[2]
        again = by_row(check(home)[0])[2]
        self.assertEqual(first["status"], "check")
        self.assertEqual((again["status"], again["reason"]), ("check", first["reason"]))


class NoteOnTheBannerTest(unittest.TestCase):
    """U13: with nothing waiting the agent's note was never seen (M-94)."""

    def banner(self, rows, note):
        home, rid = start_add()
        write_proposal(home, rid, rows, notes=note)
        check(home)
        return helpers.run(home, "card")[0]["intake"]

    def test_it_rides_on_the_banner(self):
        got = self.banner([row(1, "ldl_c", "LDL", "104", "mg/dL")], "Page 2 was unreadable.")
        self.assertEqual(got["note"], "Your agent's note: Page 2 was unreadable.")

    def test_no_note_says_nothing(self):
        self.assertEqual(self.banner([row(1, "ldl_c", "LDL", "104", "mg/dL")], "")["note"], "")

    def test_while_a_row_waits_review_shows_it_instead(self):
        rows = [row(1, "ldl_c", "LDL", "104", "mg/dL"), row(2, "hdl_c", "HDL", "bad", "mg/dL")]
        self.assertEqual(self.banner(rows, "Page 2 was unreadable.")["note"], "")

    def test_the_window_paints_it(self):
        # round 18: on Records, with the banner
        self.assertIn("root.card.intake.note", text_of("qml", "views", "Records.qml"))


if __name__ == "__main__":
    unittest.main()
