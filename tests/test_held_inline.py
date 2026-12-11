"""Round 64, item 1 (the owner's decision: "just flagged show up", and no trip to a separate Review screen): the values
of a document that wait show on its own Records line, "12 saved, 1 to check", with Keep all and View › beside Remove,
and each value beneath it with why it waits, ✓ and ✗. Clicking the value corrects it and keeps it. The bar card and the
banner after Add say it in one line. Review is gone. Engine runs only: tests/test_held_once.py clicks through the real
window. Every value is synthetic (tests/fixtures/round62)."""

import json
import os
import subprocess
import unittest

import helpers
import scenarios
from test_add import check, row, write_proposal
from test_only_flagged import ROWS, TEXT, added, saved
from vitruvian import verbs_add
from vitruvian.record import gone

NAME = os.path.basename(TEXT)
BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
# an agent's prompt carries this: a run under it is the agent's, never the person's
MARK = "Vitruvian request 01TESTREQUEST. Read the brief."
ZERO = row(4, "hs_crp", "HS CRP", "04", "mg/L")


def live(home):
    """The document values that count: none withdrawn, as the record reads its voids."""
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        entries = [json.loads(line) for line in f]
    out = gone(entries)
    return [e for e in saved(home) if e["id"] not in out and not e.get("void")]


def waiting_line(card):
    lines = [ln for g in card["records"]["groups"] for ln in g["lines"] + g["more"]]
    found = [ln for ln in lines if ln.get("waiting")]
    return found[0] if found else None


def doc_lines(card):
    return [ln for g in card["records"]["groups"] for ln in g["lines"] + g["more"] if ln["name"] == NAME]


def read(rows, agent=None):
    home, rid, _ = added(TEXT, agent)
    write_proposal(home, rid, rows)
    out, code = check(home)
    assert code == 0, out
    return home, rid


def card(home):
    out, code = helpers.run(home, "card")
    assert code == 0, out
    return out


class OneFlaggedValue(unittest.TestCase):
    """A text PDF with one value printed "04": three save, that one waits on the document's line."""

    def setUp(self):
        self.home, self.rid = read(ROWS + [ZERO])

    def test_its_line_says_what_saved_and_what_waits(self):
        line = waiting_line(card(self.home))
        self.assertEqual(line["what"], "3 saved, 1 to check")
        self.assertEqual(line["name"], NAME)
        self.assertEqual(line["view"], "View ›")
        self.assertTrue(line["remove"])

    def test_the_value_waits_beneath_it_with_why(self):
        held = card(self.home)["held"]
        self.assertEqual(held["id"], self.rid)
        self.assertEqual([r["value"] for r in held["rows"]], ["04 mg/L"])
        self.assertEqual(held["rows"][0]["date"], "Oct 14")
        self.assertIn("starts with a zero", held["rows"][0]["status_text"])
        self.assertTrue(held["rows"][0]["savable"])
        self.assertTrue(held["rows"][0]["fixable"])

    def test_there_is_no_review_screen(self):
        c = card(self.home)
        self.assertNotIn("review", c)
        self.assertEqual(c["start_view"], "records")
        self.assertEqual((c["dropdown"].get("held") or {}).get("text"), "1 value to check ›")
        self.assertIn({"text": "1 value to check", "attention": True}, c["quick"]["lines"])

    def test_the_banner_says_it_in_one_line(self):
        banner = card(self.home)["intake"]
        self.assertEqual(banner["text"], "Added 3 values from your Oct 14 lab report · 1 to check")
        self.assertEqual(banner["undo"], "Undo")

    def test_keep_saves_it_as_it_reads(self):
        out, code = helpers.run(self.home, "approve", self.rid, "4")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(e["value"] for e in live(self.home) if e["metric"] == "hs_crp"), [4.0])
        c = card(self.home)
        self.assertIsNone(c["held"])
        self.assertIsNone(waiting_line(c))
        self.assertEqual(doc_lines(c)[0]["what"], "4 values")

    def test_drop_never_saves_it_and_the_line_reads_as_any_other(self):
        out, code = helpers.run(self.home, "drop", self.rid, "4")
        self.assertEqual((code, out["open"]), (0, False), out)
        self.assertNotIn("hs_crp", [e["metric"] for e in live(self.home)])
        c = card(self.home)
        self.assertIsNone(c["held"])
        self.assertEqual(doc_lines(c)[0]["what"], "3 values")
        self.assertFalse(doc_lines(c)[0]["waiting"])
        self.assertEqual(doc_lines(c)[0]["view"], "")

    def test_correcting_the_value_keeps_the_correction(self):
        out, code = helpers.run(self.home, "fix-row", self.rid, "4", "0.4", "mg/L")
        self.assertEqual((code, out["row"]["status"]), (0, "ok"), out)
        out, code = helpers.run(self.home, "approve", self.rid, "4")
        self.assertEqual(code, 0, out)
        self.assertEqual([e["value"] for e in live(self.home) if e["metric"] == "hs_crp"], [0.4])

    def test_view_names_the_stored_copy_and_opens_nothing_in_a_test(self):
        out, code = helpers.run(self.home, "view-doc", self.rid)
        self.assertEqual(code, 0, out)
        self.assertEqual(os.path.dirname(out["path"]), os.path.join(self.home, "docs"))
        self.assertTrue(out["path"].endswith(".pdf") and os.path.isfile(out["path"]))
        self.assertFalse(out["opened"])

    def test_remove_takes_back_the_whole_document(self):
        out, code = helpers.run(self.home, "undo", self.rid)
        self.assertEqual(code, 0, out)
        self.assertEqual(live(self.home), [])
        c = card(self.home)
        self.assertIsNone(c["held"])
        self.assertIsNone(waiting_line(c))

    def test_restore_brings_back_the_saved_values_and_the_one_that_waits(self):
        helpers.run(self.home, "undo", self.rid)
        out, code = helpers.run(self.home, "restore", self.rid)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(live(self.home)), 3)
        self.assertEqual(waiting_line(card(self.home))["what"], "3 saved, 1 to check")


class KeepAll(unittest.TestCase):
    def test_keep_all_keeps_every_value_that_waits_in_one_click(self):
        rows = ROWS[:2] + [row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL", unsure=True), ZERO]
        home, rid = read(rows)
        held = card(home)["held"]
        self.assertEqual(held["keep_all"], "Keep all")
        out, code = helpers.run(home, "approve", rid, *[str(r["row"]) for r in held["rows"] if r["savable"]], "--all")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(e["metric"] for e in live(home)), ["hdl_c", "hs_crp", "ldl_c", "triglycerides"])
        self.assertIsNone(card(home)["held"])

    def test_one_value_has_no_keep_all_beside_its_own_check(self):
        home, _ = read(ROWS + [ZERO])
        self.assertEqual(card(home)["held"]["keep_all"], "")


class NothingSaved(unittest.TestCase):
    def test_a_read_whose_values_all_wait_still_shows_on_its_line(self):
        home, rid = read([dict(r, unsure=True) for r in ROWS])
        c = card(home)
        line = waiting_line(c)
        self.assertEqual((line["what"], line["name"], line["remove"]), ("3 to check", NAME, True))
        self.assertEqual(len(c["held"]["rows"]), 3)
        self.assertEqual(c["intake"]["text"], f"3 values from {NAME} to check")
        self.assertEqual(c["intake"]["undo"], "")

    def test_dropping_every_value_ends_the_document(self):
        home, rid = read([dict(r, unsure=True) for r in ROWS])
        out, code = helpers.run(home, "drop", rid, "1", "2", "3")
        self.assertEqual((code, out["open"]), (0, False), out)
        self.assertFalse(os.path.exists(os.path.join(home, "request.json")))
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        c = card(home)
        self.assertIsNone(c["held"])
        self.assertEqual(doc_lines(c), [])

    def test_a_document_with_nothing_tracked_says_so_and_waits_for_nothing(self):
        home, rid = read([])
        c = card(home)
        self.assertIsNone(c["held"])
        self.assertIsNone(waiting_line(c))
        self.assertEqual((c["intake"] or {}).get("text"), f"Nothing Vitruvian tracks was found in {NAME}.")
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        out, code = helpers.run(home, "add", TEXT)
        self.assertEqual(code, 0, out)


class PlanNudge(unittest.TestCase):
    def test_the_plan_s_line_points_at_records(self):
        from vitruvian import views_plan

        self.assertEqual(views_plan.RECORDS_LINK, "Records ›")
        self.assertEqual(views_plan.waiting_text(1), "1 value to check isn't in this plan")


class Guards(unittest.TestCase):
    def test_a_typed_note_has_no_view(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add-text", "HS CRP 04 mg/L on 10/14/2026")
        self.assertEqual(code, 0, out)
        write_proposal(home, out["request_id"], [ZERO])
        check(home)
        line = waiting_line(card(home))
        self.assertEqual((line["what"], line["view"]), ("1 to check", ""))
        out, code = helpers.run(home, "view-doc", line["proposal"])
        self.assertEqual(code, 1, out)

    def test_an_agents_run_never_drops_a_value(self):
        home, rid = read(ROWS + [ZERO])
        script = '"$0" drop "$1" 4; rc=$?; : done; exit $rc'
        proc = subprocess.run(
            ["bash", "-c", script, BIN, rid, MARK], capture_output=True, text=True, env=helpers.engine_env(home)
        )
        out = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, out.get("error")), (1, verbs_add.WINDOW_ONLY), out)
        self.assertEqual(len(card(home)["held"]["rows"]), 1)


if __name__ == "__main__":
    unittest.main()
