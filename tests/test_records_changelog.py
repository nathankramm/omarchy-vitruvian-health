"""D167, D173: Records as a changelog grouped by kind, Remove (Undo) by document (proposal id) and
Restore, append-only."""

import os
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from scenarios import d


def lab(metric, value, ago, pid, sha="a" * 64, name="lab.pdf", unit="mg/dL", **more):
    return helpers.entry(
        metric,
        value,
        d(ago),
        "document",
        unit=unit,
        doc={"sha256": sha, "name": name},
        proposal=pid,
        approved_via="window",
        orig={"value": f"{value:g}", "unit": unit, "label": metric.upper()},
        **more,
    )


def typed(metric, value, ago, pid):
    return lab(metric, value, ago, pid, sha="t" * 64, name="Typed note \u00b7 Oct 30, 2026", unit="mmHg")


def imported(metric, value, ago, stamp, source="apple_health", **more):
    more.setdefault("key", f"{source}|{metric}|{d(ago)}")
    return helpers.entry(metric, value, d(ago), source, unit="bpm", recorded=stamp, **more)


def card_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + entries)
    card, _ = helpers.run(home, "card")
    return home, card


def groups(card):
    return {g["id"]: g for g in card["records"]["groups"]}


def texts(group):
    """Each live line as "date · count" (the group's heading is its kind, D173)."""
    return [f"{ln['date']} · {ln['what']}" for ln in group["lines"] + group["more"] if not ln["removed"]]


def index_lines(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return f.read().splitlines()


class GroupsTest(unittest.TestCase):
    def test_the_four_groups_in_order(self):
        _, card = card_of(
            [
                lab("ldl_c", 112, 10, "P1"),
                imported("resting_hr", 58, 3, "2026-10-27T07:00:00-05:00"),
                typed("bp_systolic", 128, 2, "P2"),
                lab("body_fat_pct", 18.6, 5, "P3", name="dexa.pdf", unit="%"),
            ]
        )
        self.assertEqual(
            [(g["id"], g["title"]) for g in card["records"]["groups"]],
            [("labs", "Lab reports"), ("imports", "Imports"), ("typed", "Typed notes"), ("other", "Other documents")],
        )
        self.assertEqual(texts(groups(card)["labs"]), ["Oct 20 · 1 value"])
        # round 33, M17: a typed note says its values
        self.assertEqual(texts(groups(card)["typed"]), ["Oct 28 · 1 value: Systolic blood pressure 128 mmHg"])
        self.assertEqual(texts(groups(card)["other"]), ["Oct 25 · DEXA scan · 1 value"])
        self.assertEqual(groups(card)["typed"]["lines"][0]["name"], "")
        self.assertEqual(groups(card)["labs"]["lines"][0]["name"], "lab.pdf")

    def test_a_document_line_dates_by_its_newest_reading(self):
        _, card = card_of([lab("ldl_c", 112, 10, "P1"), lab("hdl_c", 51, 8, "P1"), lab("apob", 86, 12, "P1")])
        self.assertEqual(texts(groups(card)["labs"]), ["Oct 22 · 3 values"])

    def test_newest_first_three_then_show_all(self):
        _, card = card_of([lab("ldl_c", 100 + i, 10 * i + 1, f"P{i}", sha=f"{i}" * 64) for i in range(5)])
        g = groups(card)["labs"]
        self.assertEqual([ln["date"] for ln in g["lines"]], ["Oct 29", "Oct 19", "Oct 9"])
        self.assertEqual([ln["date"] for ln in g["more"]], ["Sep 29", "Sep 19"])
        self.assertEqual(g["show_all"], "Show all (5) ›")
        _, card = card_of([lab("ldl_c", 100 + i, i + 1, f"P{i}", sha=f"{i}" * 64) for i in range(3)])
        self.assertEqual((groups(card)["labs"]["show_all"], groups(card)["labs"]["more"]), ("", []))

    def test_imports_collapse_to_one_line_per_source(self):
        """One line per source; its runs, one `recorded` time each before runs had ids, behind Show all (round 26)."""
        stamps = [f"2026-10-{day}T07:00:00-05:00" for day in (12, 20, 29)]
        entries = [imported("resting_hr", 58, 30 - i, s) for i, s in enumerate(stamps)]
        entries.append(imported("resting_hr", 60, 1, stamps[2], source="health_connect"))
        _, card = card_of(entries)
        sources = groups(card)["imports"]["sources"]
        self.assertEqual(
            [(s["text"], s["show_all"]) for s in sources],
            [
                ("Apple Health \u00b7 last import Oct 29", "Show all (3) \u203a"),
                ("Health Connect \u00b7 last import Oct 29", "Show all (1) \u203a"),
            ],
        )
        self.assertEqual([ln["date"] for ln in sources[0]["runs"]], ["Oct 29", "Oct 20", "Oct 12"])
        self.assertEqual(groups(card)["imports"]["lines"], [])

    def test_an_entry_without_a_proposal_id_is_removed_by_its_sha(self):
        """Round 30, B-9: it had no Remove; its line goes by its "sha:" key now (test_legacy_remove.py)."""
        old = lab("ldl_c", 112, 10, None)
        del old["proposal"]
        _, card = card_of([old])
        line = groups(card)["labs"]["lines"][0]
        self.assertEqual((line["remove"], line["proposal"]), (True, "sha:" + "a" * 64))

    def test_nothing_added(self):
        _, card = card_of([])
        self.assertEqual((card["records"]["groups"], card["records"]["empty"]), ([], True))


class UndoTest(unittest.TestCase):
    def test_undo_voids_that_documents_entries_and_the_line_leaves(self):
        home, _ = card_of(
            [lab("ldl_c", 112, 10, "P1"), lab("hdl_c", 51, 10, "P1"), lab("apob", 86, 5, "P2", sha="b" * 64)]
        )
        before = index_lines(home)
        out, code = helpers.run(home, "undo", "P1")
        self.assertEqual((code, out["undone"]), (0, 2), out)
        after = index_lines(home)
        # append-only: every earlier line unchanged, two void entries appended
        self.assertEqual(after[: len(before)], before)
        self.assertEqual(len(after), len(before) + 2)
        card, _ = helpers.run(home, "card")
        self.assertEqual(texts(groups(card)["labs"]), ["Oct 25 · 1 value"])
        self.assertEqual([r["id"] for r in card["health"]["labs"]], ["apob"])
        out, code = helpers.run(home, "undo", "P1")
        self.assertNotEqual(code, 0, out)

    def test_identical_typed_notes_are_undone_by_proposal_not_sha256(self):
        home, _ = card_of([typed("bp_systolic", 128, 3, "P1"), typed("bp_systolic", 128, 1, "P2")])
        helpers.run(home, "undo", "P2")
        card, _ = helpers.run(home, "card")
        self.assertEqual(texts(groups(card)["typed"]), ["Oct 27 · 1 value: Systolic blood pressure 128 mmHg"])
        self.assertEqual([ln["proposal"] for ln in groups(card)["typed"]["lines"] if not ln["removed"]], ["P1"])

    def test_a_superseded_entry_is_current_again(self):
        older = lab("ldl_c", 112, 10, "P0", sha="0" * 64)
        newer = lab("ldl_c", 250, 10, "P1", supersedes=older["id"])
        home, card = card_of([older, newer])
        self.assertEqual(card["health"]["labs"][0]["text"], "250 mg/dL")
        helpers.run(home, "undo", "P1")
        card, _ = helpers.run(home, "card")
        self.assertEqual([r["text"] for r in card["health"]["labs"]], ["112 mg/dL"])
        # the oracle agrees, with its own code
        entries = [__import__("json").loads(line) for line in index_lines(home)]
        live = oracle.effective(entries, scenarios.TODAY)
        self.assertEqual([e["value"] for e in live if e["metric"] == "ldl_c"], [112])

    def test_a_correction_still_replaces_what_it_corrected(self):
        """Without a void, a supersede chain keeps only its end (no regression)."""
        first = helpers.entry("waist", 120.0, d(3))
        fix = helpers.entry("waist", 100.0, d(3), supersedes=first["id"])
        again = helpers.entry("waist", 98.0, d(3), supersedes=fix["id"])
        live = oracle.effective(scenarios.height_only() + [first, fix, again], scenarios.TODAY)
        self.assertEqual([e["value"] for e in live if e["metric"] == "waist"], [98.0])
        from vitruvian.record import Record

        engine = Record(scenarios.height_only() + [first, fix, again], scenarios.TODAY)
        self.assertEqual([e["value"] for e in engine.of("waist")], [98.0])

    def test_the_day_goes_back_to_the_import(self):
        """A document wins its day over an import (B19) on a measurement; after Undo the import stands for the day.
        A daily value takes the import's either way (round 26)."""
        imp = helpers.entry(
            "weight", 95.0, d(2), "apple_health", key="apple|weight|2", recorded="2026-10-28T07:00:00-05:00"
        )
        doc = lab("weight", 90.0, 2, "P1", unit="kg")
        home, card = card_of([imp, doc])
        self.assertEqual(card["body"]["weight"]["you"], "198.4 lb")
        helpers.run(home, "undo", "P1")
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["body"]["weight"]["you"], "209.4 lb")

    def test_a_document_id_never_removes_an_import(self):
        imp = imported("resting_hr", 58, 2, "2026-10-28T07:00:00-05:00", proposal="P9")
        home, _ = card_of([imp])
        out, code = helpers.run(home, "undo", "P9")
        self.assertNotEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["health"]["daily"][0]["mean30"], "58 bpm")

    def test_undo_discards_a_review_still_waiting_for_that_document(self):
        import test_add

        home, rid = test_add.start_add()
        test_add.write_proposal(home, rid, test_add.LIPIDS[:1])
        out, code = helpers.run(home, "undo", rid)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        self.assertTrue(os.path.exists(os.path.join(home, "proposals", f"{rid}.json")))


class SampleTest(unittest.TestCase):
    def test_the_samples_documents_carry_proposal_ids_and_archives(self):
        import json

        for name in ("sample", "sample-review"):
            folder = os.path.join(helpers.FIXTURES, name)
            entries = [json.loads(line) for line in index_lines(folder)]
            docs = [e for e in entries if e["source"] == "document"]
            self.assertTrue(docs and all(e.get("proposal") for e in docs), name)
            for pid in {e["proposal"] for e in docs}:
                if pid == waiting_request(folder):
                    # what passed is saved while the rest wait: the proposal stays open, no archive yet (round 64)
                    self.assertFalse(os.path.exists(os.path.join(folder, "proposals", f"{pid}.json")), name)
                    continue
                with open(os.path.join(folder, "proposals", f"{pid}.json"), encoding="utf-8") as f:
                    archive = json.load(f)
                self.assertEqual(
                    sorted(archive["entries"]), sorted(e["id"] for e in docs if e["proposal"] == pid), name
                )


def waiting_request(folder):
    import json

    try:
        with open(os.path.join(folder, "proposal.json"), encoding="utf-8") as f:
            return json.load(f)["request_id"]
    except FileNotFoundError:
        return None


class KindTest(unittest.TestCase):
    """Under Other documents each line says what the document is, never "Document" (D173)."""

    def test_dexa_body_scan_and_visit_note(self):
        _, card = card_of(
            [
                lab("body_fat_pct", 18.6, 5, "P1", sha="1" * 64, name="DXA results.pdf", unit="%"),
                lab("body_fat_pct", 19.0, 9, "P2", sha="2" * 64, name="inbody.pdf", unit="%"),
                lab("bp_systolic", 122, 12, "P3", sha="3" * 64, name="visit.pdf", unit="mmHg"),
            ]
        )
        self.assertEqual(
            texts(groups(card)["other"]),
            ["Oct 25 · DEXA scan · 1 value", "Oct 21 · Body scan · 1 value", "Oct 18 · Visit note · 1 value"],
        )
        self.assertNotIn("Document", str(card["records"]))

    def test_lab_and_typed_lines_never_repeat_their_heading(self):
        _, card = card_of([lab("ldl_c", 112, 10, "P1"), typed("bp_systolic", 128, 2, "P2")])
        for line in groups(card)["labs"]["lines"] + groups(card)["typed"]["lines"]:
            self.assertNotIn("Lab report", line["what"])
            self.assertNotIn("Typed note", line["what"])


class RemoveRestoreTest(unittest.TestCase):
    def setUp(self):
        self.home, _ = card_of(
            [lab("ldl_c", 112, 10, "P1"), lab("hdl_c", 51, 10, "P1"), lab("apob", 86, 5, "P2", sha="b" * 64)]
        )

    def labs_line(self, pid):
        card, _ = helpers.run(self.home, "card")
        g = groups(card)["labs"]
        return card, next(ln for ln in g["lines"] + g["more"] if ln["proposal"] == pid)

    def test_the_line_asks_with_its_count(self):
        _, line = self.labs_line("P1")
        self.assertEqual((line["remove"], line["remove_ask"], line["removed"]), (True, "Remove 2 values?", False))

    def test_a_removed_document_keeps_its_line_as_removed(self):
        helpers.run(self.home, "undo", "P1")
        card, line = self.labs_line("P1")
        self.assertEqual((line["removed"], line["remove"], line["what"]), (True, False, "2 values"))
        g = groups(card)["labs"]
        self.assertEqual((g["live"], g["show_all"]), (1, ""))
        self.assertFalse(card["records"]["empty"])

    def test_restore_un_voids_exactly_those_entries(self):
        helpers.run(self.home, "undo", "P1")
        before = index_lines(self.home)
        out, code = helpers.run(self.home, "restore", "P1")
        self.assertEqual((code, out["restored"]), (0, 2), out)
        after = index_lines(self.home)
        # append-only: two more void entries, each withdrawing one of Remove's
        self.assertEqual(after[: len(before)], before)
        import json

        removes = {json.loads(x)["id"] for x in before if json.loads(x).get("undo") == "P1"}
        added = [json.loads(x) for x in after[len(before) :]]
        self.assertEqual({e["supersedes"] for e in added}, removes)
        self.assertTrue(all(e["void"] and e["source"] == "restore" for e in added))
        card, line = self.labs_line("P1")
        self.assertEqual((line["removed"], line["remove"]), (False, True))
        self.assertEqual(sorted(r["id"] for r in card["health"]["labs"]), ["apob", "hdl_c", "ldl_c"])
        # the oracle agrees, with its own code
        live = oracle.effective([json.loads(x) for x in after], scenarios.TODAY)
        self.assertEqual(sorted(e["metric"] for e in live if e["source"] == "document"), ["apob", "hdl_c", "ldl_c"])
        # once restored, there is nothing left to restore
        self.assertNotEqual(helpers.run(self.home, "restore", "P1")[1], 0)

    def test_restore_brings_back_only_that_document(self):
        helpers.run(self.home, "undo", "P1")
        helpers.run(self.home, "undo", "P2")
        helpers.run(self.home, "restore", "P1")
        card, _ = helpers.run(self.home, "card")
        self.assertEqual(sorted(r["id"] for r in card["health"]["labs"]), ["hdl_c", "ldl_c"])

    def test_remove_again_after_restore(self):
        helpers.run(self.home, "undo", "P1")
        helpers.run(self.home, "restore", "P1")
        out, code = helpers.run(self.home, "undo", "P1")
        self.assertEqual((code, out["undone"]), (0, 2), out)
        card, _ = helpers.run(self.home, "card")
        self.assertEqual([r["id"] for r in card["health"]["labs"]], ["apob"])
        out, code = helpers.run(self.home, "restore", "P1")
        self.assertEqual((code, out["restored"]), (0, 2), out)

    def test_nothing_to_restore_is_refused(self):
        out, code = helpers.run(self.home, "restore", "P1")
        self.assertNotEqual(code, 0, out)

    def test_a_removed_document_does_not_take_a_shown_place(self):
        home, _ = card_of([lab("ldl_c", 100 + i, i + 1, f"P{i}", sha=f"{i}" * 64) for i in range(5)])
        helpers.run(home, "undo", "P0")
        card, _ = helpers.run(home, "card")
        g = groups(card)["labs"]
        self.assertEqual([ln["removed"] for ln in g["lines"]], [True, False, False, False])
        self.assertEqual((len(g["more"]), g["show_all"]), (1, "Show all (4) ›"))


class RecordsViewTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            self.qml = f.read()

    def test_remove_asks_in_place_until_esc_or_no(self):
        self.assertIn('text: "Remove"', self.qml)
        self.assertNotIn('text: "Undo"', self.qml)
        # round 78 (item 103): no timer takes the question back, as none takes a notice down; Esc or No does
        self.assertNotIn("interval: 5000", self.qml)
        # Esc takes back Remove's question, and Restore from a backup's beside it (round 34)
        self.assertIn('Keys.onEscapePressed: {\n        root.asking = "";', self.qml)
        self.assertIn("text: entry.modelData.remove_ask", self.qml)
        # round 25: while the banner asks for the same document, the line keeps its Remove and asks nothing
        self.assertIn(
            "visible: entry.modelData.remove === true"
            " && (root.asking !== entry.modelData.proposal || root.bannerAsking)",
            self.qml,
        )
        # an outlined button at the row's height, as every action looks at rest, and no dialog (D187)
        remove = self.qml.split('objectName: "records-remove"', 1)[1].split("}", 1)[0]
        self.assertTrue(self.qml.split('objectName: "records-remove"', 1)[0].rstrip().endswith("VButton {"))
        self.assertIn("compact: true", remove)

    def test_yes_removes_and_restore_un_voids(self):
        self.assertIn('root.host.run(["undo", proposalId]', self.qml)
        self.assertIn('root.host.run(["restore", proposalId]', self.qml)
        self.assertIn('text: "Removed"', self.qml)
        self.assertIn("return !line.removed || root.offered(line);", self.qml)
        # Restore for a day after the Remove, whatever the window did since (round 35, G-2)
        self.assertIn("line.restorable === true", self.qml)

    def test_columns_and_show_all(self):
        for field in ("text: entry.modelData.date", "text: entry.modelData.what", "text: entry.modelData.name"):
            self.assertIn(field, self.qml)
        self.assertIn("width: root.dateWidth", self.qml)
        self.assertIn("group.lines.concat(group.more)", self.qml)
        # Imports: a line per source, its runs once opened (round 26)
        self.assertIn("out = out.concat(source.runs);", self.qml)


if __name__ == "__main__":
    unittest.main()
