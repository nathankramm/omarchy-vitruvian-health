"""Remove and Discard delete the stored copy (round 25, review #23 and the owner's item 26): Discard offers no Restore,
so its copy and archive go at once; a removed document's copy goes once Restore is no longer offered (the Records view
closes and calls `forget`). A copy another live document reads (identical typed notes share one) stays. Before, a
wrong file stayed in docs/, unlisted and readable to every later agent."""

import json
import os
import time
import unittest

import helpers
from test_lab_range_data import person, propose


def docs(home):
    folder = os.path.join(home, "docs")
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def pending_id(home):
    with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
        return json.load(f)["request_id"]


class DiscardTest(unittest.TestCase):
    def test_discard_deletes_the_copy_and_its_archive(self):
        home = person()
        propose(home, "Desirable <100")  # waits in Records: its range has words
        pid = pending_id(home)
        self.assertEqual(len(docs(home)), 1)
        # ✗ on its one value ends it as Discard did (round 64)
        out, code = helpers.drop_all(home, pid)
        self.assertEqual(code, 0, out)
        self.assertEqual(docs(home), [])
        self.assertFalse(os.path.exists(os.path.join(home, "proposals", f"{pid}.json")))


class ForgetTest(unittest.TestCase):
    def test_a_removed_documents_copy_goes(self):
        home = person()
        out, _ = propose(home, "<100")
        self.assertEqual(out["saved"], 1)
        pid = pending_id(home)
        helpers.run(home, "undo", pid)
        out, code = helpers.run(home, "forget", pid)
        self.assertEqual((code, out.get("forgotten")), (0, 1), out)
        self.assertEqual(docs(home), [])

    def test_a_document_still_counting_is_refused(self):
        home = person()
        propose(home, "<100")
        pid = pending_id(home)
        out, code = helpers.run(home, "forget", pid)
        self.assertNotEqual(code, 0)
        self.assertEqual(len(docs(home)), 1)

    def test_a_copy_another_document_reads_stays(self):
        home = person()
        propose(home, "<100")
        first = pending_id(home)
        # the same typed note (one sha256, one copy), its row read as another value that saves: under its own label,
        # since a label naming another metric waits in Review (round 44, F6)
        out, _ = propose(home, "<100", metric="hdl_c", written="HDL CHOLESTEROL")
        self.assertEqual(out["saved"], 1, out)
        helpers.run(home, "undo", first)
        out, code = helpers.run(home, "forget", first)
        self.assertEqual((code, out.get("forgotten")), (0, 0), out)
        self.assertEqual(len(docs(home)), 1)


def two_rows(home):
    """LDL saves at once; HDL, its range in words, waits in Review."""
    out, code = helpers.run(home, "add-text", "LDL 104 mg/dL, HDL 55 mg/dL from my lab")
    assert code == 0, out
    with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
        req = json.load(f)
    row = {"page": 1, "unit_as_written": "mg/dL", "date_as_written": "2026-10-20"}
    rows = [
        {
            **row,
            "row": 1,
            "metric": "ldl_c",
            "label_as_written": "LDL",
            "value_as_written": "104",
            "lab_range_as_written": "<100",
        },
        {
            **row,
            "row": 2,
            "metric": "hdl_c",
            "label_as_written": "HDL",
            "value_as_written": "55",
            "lab_range_as_written": "Desirable >40",
        },
    ]
    proposal = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"]},
        "rows": rows,
    }
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    out, code = helpers.run(home, "proposal-check")
    assert (code, out.get("saved"), out.get("waiting")) == (0, 1, 1), out
    return req["request_id"]


class InUseTest(unittest.TestCase):
    """Round 28, review #19 and #20: a copy stays while any value from it counts, or a waiting request names it."""

    def test_discard_keeps_the_copy_of_a_saved_value(self):
        home = person()
        pid = two_rows(home)
        out, code = helpers.drop_all(home, pid)
        self.assertEqual((code, out.get("open")), (0, False), out)
        self.assertEqual(len(docs(home)), 1)

    def test_a_removed_document_dropped_again_keeps_its_copy(self):
        home = person()
        propose(home, "<100")
        first = pending_id(home)
        helpers.run(home, "undo", first)
        # the same note again: one sha256, so the new request reads the same copy
        out, code = helpers.run(home, "add-text", "LDL-CHOLESTEROL 104 mg/dL from my lab")
        self.assertEqual(code, 0, out)
        # Records reloads and forgets what it removed
        out, code = helpers.run(home, "forget", first)
        self.assertEqual((code, out.get("forgotten")), (0, 0), out)
        self.assertEqual(len(docs(home)), 1)


def aged(path, seconds):
    then = time.time() - seconds
    os.utime(path, (then, then))


class SweepTest(unittest.TestCase):
    """Round 28, review #18: a copy no live value and no waiting request reads goes a day on, however it was left."""

    def test_an_add_never_answered(self):
        home = person()
        helpers.run(home, "add-text", "LDL 104 mg/dL from my lab")
        aged(os.path.join(home, "request.json"), 11 * 60)
        (copy,) = docs(home)
        aged(os.path.join(home, "docs", copy), 25 * 60 * 60)
        helpers.run(home, "card")
        self.assertEqual(docs(home), [])

    def test_a_remove_whose_forget_never_ran(self):
        home = person()
        propose(home, "<100")
        helpers.run(home, "undo", pending_id(home))
        (copy,) = docs(home)
        aged(os.path.join(home, "docs", copy), 25 * 60 * 60)
        helpers.run(home, "card")
        self.assertEqual(docs(home), [])

    def test_a_copy_a_value_reads_stays(self):
        home = person()
        propose(home, "<100")
        (copy,) = docs(home)
        aged(os.path.join(home, "docs", copy), 25 * 60 * 60)
        helpers.run(home, "card")
        self.assertEqual(docs(home), [copy])

    def test_a_fresh_copy_stays_and_another_file_is_never_touched(self):
        home = person()
        helpers.run(home, "add-text", "LDL 104 mg/dL from my lab")
        aged(os.path.join(home, "request.json"), 11 * 60)
        mine = os.path.join(home, "docs", "thesis.txt")
        with open(mine, "w", encoding="utf-8") as f:
            f.write("not Vitruvian's")
        aged(mine, 25 * 60 * 60)
        helpers.run(home, "card")
        self.assertEqual(len(docs(home)), 2)


class TheWindowTest(unittest.TestCase):
    def test_records_forgets_nothing_when_it_closes(self):
        """Round 35, G-2: Restore stays a day after the Remove, so the view forgets nothing on leaving; the copy goes
        with the day-old sweep (AgedFromItsRemoveTest)."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertNotIn('"forget"', qml)


class AgedFromItsRemoveTest(unittest.TestCase):
    """Round 33, M21: a copy two days old went the moment its document was removed (the sweep ages a copy from when it
    was written), so Restore brought the values back without it. A copy's day now counts from its Remove."""

    def test_an_old_copys_document_removed_and_restored_keeps_it(self):
        home = person()
        out, _ = propose(home, "<100")
        self.assertEqual(out["saved"], 1)
        pid = pending_id(home)
        two_days_ago = time.time() - 2 * 24 * 60 * 60
        for name in docs(home):
            os.utime(os.path.join(home, "docs", name), (two_days_ago, two_days_ago))
        helpers.run(home, "undo", pid)
        helpers.run(home, "card")
        self.assertEqual(len(docs(home)), 1)
        out, code = helpers.run(home, "restore", pid)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(docs(home)), 1)


if __name__ == "__main__":
    unittest.main()
