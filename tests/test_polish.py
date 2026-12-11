"""D173, the polish round: what each view says, and where."""

import os
import shutil
import tempfile
import unittest

import helpers
import scenarios
from scenarios import d, height_only, weights


def card_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    return helpers.run(home, "card")[0]


def sample_card(name="sample"):
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    shutil.copytree(os.path.join(helpers.FIXTURES, name), home)
    return helpers.run(home, "card")[0]


class BodyWeightTest(unittest.TestCase):
    """The 7-day average is said in the weight row's name; no lone label in a column."""

    def test_a_full_week(self):
        w = sample_card()["body"]["weight"]
        self.assertEqual((w["label"], w["note"]), ("Weight, 7-day average", ""))

    def test_a_short_week_keeps_its_count(self):
        w = card_of(height_only() + weights({0: 97.0, 1: 97.2, 2: 97.4}))["body"]["weight"]
        self.assertEqual((w["label"], w["note"]), ("Weight, 7-day average (3 days)", ""))

    def test_a_single_weigh_in_is_just_weight(self):
        w = card_of(height_only() + weights({0: 97.0, 20: 98.0}))["body"]["weight"]
        self.assertEqual((w["label"], w["note"]), ("Weight", ""))

    def test_body_fat_names_its_row(self):
        self.assertEqual(sample_card()["body"]["body_fat"]["label"], "Body fat")

    def test_the_view_paints_the_engines_name(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Body.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn("text: measured.modelData.row ? measured.modelData.row.label", qml)
        self.assertNotIn('"label": "Weight"', qml)


class HealthTest(unittest.TestCase):
    def test_no_import_line_at_the_foot(self):
        self.assertNotIn("sources", sample_card()["health"])

    def test_the_fitness_line_says_only_what_no_row_says(self):
        status = sample_card()["health"]["fitness_status"]
        self.assertEqual(
            status,
            {"text": "Due Dec 30", "due": False, "button": "Start fitness tests"},
        )

    def test_the_newest_test_is_the_last(self):
        old = helpers.entry("pushups", 30.0, d(200), unit="count")
        new = helpers.entry("one_leg_stand", 20.0, d(10), unit="s")
        status = card_of(height_only() + [old, new])["health"]["fitness_status"]
        self.assertEqual(status["text"], "Due Jan 19, 2027")

    def test_a_due_test_says_today(self):
        status = card_of(height_only() + [helpers.entry("pushups", 30.0, d(100), unit="count")])["health"]
        # D187: due 9 days ago, so overdue since then, never "Due today"
        self.assertEqual(status["fitness_status"]["text"], "Overdue since Oct 21")
        self.assertTrue(status["fitness_status"]["due"])


class ReviewTest(unittest.TestCase):
    """Since D168 only held rows reach the review: Confirm saves one, Confirm all every one."""

    def held_home(self):
        from test_change_check import LDL, row, verdicts

        prior = LDL + [
            helpers.entry("hdl_c", 52.0, "2026-10-17", "document", unit="mg/dL", proposal="POLD", doc={"sha256": "o"})
        ]
        rows = [
            row(1, "ldl_c", "LDL-C", "400", "mg/dL"),
            row(2, "hdl_c", "HDL", "5", "mg/dL"),
            row(3, "triglycerides", "TRIG", "88", "mg/dL"),
            row(4, "apob", "APOB", "86", "g/furlong"),
        ]
        home, rid, verdict = verdicts(prior, rows)
        self.assertEqual([verdict[n]["status"] for n in (1, 2, 3, 4)], ["check", "check", "ok", "held"])
        return home, rid

    def review(self, home):
        return helpers.run(home, "card")[0]["held"]

    def test_looks_right_on_rows_to_check_and_fix_on_a_held_one(self):
        home, _ = self.held_home()
        rows = {r["row"]: r for r in self.review(home)["rows"]}
        self.assertEqual(sorted(rows), [1, 2, 4])
        self.assertEqual(
            [(rows[n]["savable"], rows[n]["fixable"]) for n in (1, 2, 4)], [(True, True)] * 2 + [(False, True)]
        )
        self.assertNotIn("ticked", rows[1])

    def test_keep_all_from_two_rows(self):
        home, rid = self.held_home()
        # each of the two rows that can be kept carries a warning of its own (a large change); Keep all keeps both in
        # one click (round 64, the owner: one click for every held value; round 63 offered none)
        self.assertEqual(self.review(home)["keep_all"], "Keep all")
        out, code = helpers.run(home, "approve", rid, "1", "--via", "window")
        self.assertEqual(
            (code, out["approved"], out["open"], out["text"]), (0, 1, True, "Saved 1 value to your record.")
        )
        review = self.review(home)
        self.assertEqual([r["row"] for r in review["rows"]], [2, 4])
        # one row left that can be kept: its own ✓ is enough
        self.assertEqual(review["keep_all"], "")

    def test_saving_every_row_closes_the_review(self):
        from test_add import row, start_add, write_proposal

        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        home, rid = start_add(home)
        write_proposal(home, rid, [row(1, "ldl_c", "LDL", "104", "mg/dL"), row(2, "hdl_c", "HDL", "52", "mg/dL")])
        self.assertEqual(self.review(home)["keep_all"], "Keep all")
        out, code = helpers.run(home, "approve", rid, "1", "2", "--via", "window")
        self.assertEqual((code, out["open"], out["text"]), (0, False, "Saved 2 values to your record."))
        self.assertIsNone(self.review(home))

    def test_a_held_row_alone_keeps_it_open_and_a_duplicate_does_not(self):
        home, rid = self.held_home()
        out, _ = helpers.run(home, "approve", rid, "1", "2", "--via", "window")
        self.assertTrue(out["open"])
        self.assertEqual([r["row"] for r in self.review(home)["rows"]], [4])
        from vitruvian import intake

        rows = [{"row": 1, "status": "duplicate"}, {"row": 2, "status": "check"}]
        self.assertEqual(intake.still_open(rows, {2}), [])

    def test_each_value_has_its_own_keep_and_drop_and_no_tick_box(self):
        """Round 64: ✓ keeps one value as it reads, ✗ drops it, Keep all keeps every one that can be kept; never a tick
        box and a button that saves the ticked rows."""
        with open(os.path.join(helpers.REPO, "qml", "HeldValues.qml"), encoding="utf-8") as f:
            qml = f.read()
        for gone in ("Approve ticked rows", "ticked", "Confirm", "Discard"):
            self.assertNotIn(gone, qml)
        self.assertIn("onClicked: root.keep([line.modelData])", qml)
        self.assertIn("onClicked: root.drop(line.modelData)", qml)
        self.assertIn('root.keep(root.held.rows.filter(r => r.savable), ["--all"])', qml)


if __name__ == "__main__":
    unittest.main()
