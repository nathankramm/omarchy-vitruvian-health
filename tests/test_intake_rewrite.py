"""D183: a saved row the agent rewrites and checks again is never lost in silence. The record keeps
what was saved, the new reading waits in Review, and Confirm replaces it with `supersedes`."""

import json
import os
import unittest

import helpers
from test_add import by_row, check, row, start_add, write_proposal

CHANGED = "Your agent changed this value after it was saved: check it was read right."
FIRST = [
    row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL"),
    row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL"),
]
REWRITTEN = [
    row(1, "ldl_c", "LDL-CHOLESTEROL", "140", "mg/dL"),
    row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL"),
]


def index(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def values_of(home, metric):
    return [e["value"] for e in index(home) if e.get("metric") == metric]


def card(home):
    return helpers.run(home, "card")[0]


def lab_text(home):
    rows = [x for x in card(home)["health"]["labs"] if x["id"] == "ldl_c"]
    return rows[0].get("text", "") if rows else ""


def saved_then(rows):
    home, rid = start_add()
    write_proposal(home, rid, FIRST)
    out, code = check(home)
    assert (code, out["saved"]) == (0, 2), out
    write_proposal(home, rid, rows)
    return home, rid, check(home)


class RewrittenRowTest(unittest.TestCase):
    def test_the_new_reading_waits_to_be_checked(self):
        _, _, (out, code) = saved_then(REWRITTEN)
        self.assertEqual(code, 0)
        got = by_row(out)[1]
        self.assertEqual((got["status"], got["reason"]), ("check", CHANGED))
        self.assertEqual((out["saved"], out["waiting"]), (0, 1))

    def test_the_record_keeps_what_was_saved(self):
        home, _, _ = saved_then(REWRITTEN)
        self.assertEqual(values_of(home, "ldl_c"), [104])

    def test_review_shows_it_and_says_why(self):
        home, _, _ = saved_then(REWRITTEN)
        rows = card(home)["review"]["rows"]
        self.assertEqual([r["row"] for r in rows], [1])
        self.assertEqual(rows[0]["status_text"], CHANGED)
        self.assertTrue(rows[0]["savable"])

    def test_it_holds_a_plan_back_like_any_waiting_value(self):
        home, _, _ = saved_then(REWRITTEN)
        self.assertFalse(card(home)["plan"]["coach"]["enabled"])

    def test_confirm_replaces_it_and_keeps_the_line(self):
        home, rid, _ = saved_then(REWRITTEN)
        old = next(e for e in index(home) if e.get("metric") == "ldl_c")
        out, code = helpers.run(home, "approve", rid, "1")
        self.assertEqual((code, out["approved"], out["open"]), (0, 1, False), out)
        new = [e for e in index(home) if e.get("metric") == "ldl_c"]
        self.assertEqual([e["value"] for e in new], [104, 140])
        self.assertEqual(new[1]["supersedes"], old["id"])

    def test_after_confirm_the_record_reads_one_value(self):
        home, rid, _ = saved_then(REWRITTEN)
        helpers.run(home, "approve", rid, "1")
        c = card(home)
        self.assertIsNone(c["review"])
        lab = next(x for x in c["health"]["labs"] if x["id"] == "ldl_c")
        self.assertIn("140", lab["text"])
        self.assertEqual(c["intake"]["text"], "Added 2 values from your Oct 14 lab report")

    def test_another_check_after_confirm_stays_quiet(self):
        home, rid, _ = saved_then(REWRITTEN)
        helpers.run(home, "approve", rid, "1")
        write_proposal(home, rid, REWRITTEN)
        out, code = check(home)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 0, 0), out)
        self.assertEqual(values_of(home, "ldl_c"), [104, 140])

    def test_discard_keeps_what_was_saved(self):
        home, rid, _ = saved_then(REWRITTEN)
        helpers.run(home, "discard", rid)
        self.assertEqual(values_of(home, "ldl_c"), [104])
        self.assertIsNone(card(home)["review"])

    def test_a_new_date_is_a_change(self):
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL", date="10/15/2026"), FIRST[1]]
        _, _, (out, _) = saved_then(rows)
        self.assertEqual(by_row(out)[1]["reason"], CHANGED)

    def test_a_new_metric_is_a_change(self):
        rows = [row(1, "non_hdl_c", "NON HDL", "104", "mg/dL"), FIRST[1]]
        _, _, (out, _) = saved_then(rows)
        self.assertEqual(by_row(out)[1]["reason"], CHANGED)

    def test_the_same_rows_again_change_nothing(self):
        home, _, (out, code) = saved_then(FIRST)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 0, 0), out)
        self.assertEqual(values_of(home, "ldl_c"), [104])
        self.assertIsNone(card(home)["review"])

    def test_a_row_the_person_confirmed_waits_no_longer(self):
        """A check row saved by Confirm is saved: another check of the same rows waits only for the rest."""
        home, rid = start_add()
        rows = [row(1, "height", "Height", "70", "in"), row(2, "ldl_c", "LDL", "2.7", "mg/dL")]
        write_proposal(home, rid, rows)
        self.assertEqual(check(home)[0]["waiting"], 2)
        self.assertEqual(helpers.run(home, "approve", rid, "1")[1], 0)
        write_proposal(home, rid, rows)
        self.assertEqual(check(home)[0]["waiting"], 1)

    def test_a_converted_row_checked_again_holds_nothing_open(self):
        """Saved rounded to 4 places, it reads as the reading already kept (round 33, A-4, where it once read as too far
        off to be one): nothing waits, and nothing is saved twice."""
        home, rid = start_add()
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL", "2.691", "mmol/L")]
        write_proposal(home, rid, rows)
        self.assertEqual(check(home)[0]["saved"], 1)
        write_proposal(home, rid, rows)
        out = check(home)[0]
        self.assertEqual((by_row(out)[1]["status"], out["saved"], out["waiting"]), ("duplicate", 0, 0), out)

    def test_the_same_number_written_otherwise_is_no_change(self):
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL", "104.0", "mg/dL"), FIRST[1]]
        home, _, (out, _) = saved_then(rows)
        self.assertNotEqual(by_row(out)[1]["reason"], CHANGED)
        self.assertEqual((out["saved"], out["waiting"]), (0, 0))

    def test_an_unreadable_rewrite_stays_held(self):
        rows = [row(1, "ldl_c", "LDL-CHOLESTEROL", "n/a", "mg/dL"), FIRST[1]]
        home, _, (out, _) = saved_then(rows)
        self.assertEqual(by_row(out)[1]["status"], "held")
        self.assertEqual([r["row"] for r in card(home)["review"]["rows"]], [1])
        self.assertEqual(values_of(home, "ldl_c"), [104])

    def test_a_fix_on_a_rewritten_row_replaces_it_too(self):
        home, rid, _ = saved_then(REWRITTEN)
        old = next(e for e in index(home) if e.get("metric") == "ldl_c")
        helpers.run(home, "fix-row", rid, "1", "150", "mg/dL")
        helpers.run(home, "approve", rid, "1")
        new = [e for e in index(home) if e.get("metric") == "ldl_c"]
        self.assertEqual((new[-1]["value"], new[-1]["supersedes"]), (150, old["id"]))

    def test_remove_takes_out_the_replaced_reading_too(self):
        home, rid, _ = saved_then(REWRITTEN)
        helpers.run(home, "approve", rid, "1")
        out, code = helpers.run(home, "undo", rid)
        self.assertEqual(code, 0, out)
        self.assertEqual(lab_text(home), "")

    def test_restore_brings_back_the_confirmed_reading(self):
        home, rid, _ = saved_then(REWRITTEN)
        helpers.run(home, "approve", rid, "1")
        helpers.run(home, "undo", rid)
        helpers.run(home, "restore", rid)
        self.assertIn("140", lab_text(home))


if __name__ == "__main__":
    unittest.main()
