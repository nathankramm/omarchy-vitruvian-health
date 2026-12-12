"""D63: hover glance / left-click dropdown / right-click menu / full window. Every string is the card's."""

import json
import os
import shutil
import tempfile
import unittest

import helpers
import scenarios
import test_add
import test_notes


def card_of(home, **kw):
    return helpers.run(home, "card", **kw)[0]


def home_with(entries):
    home = helpers.new_home()
    if entries:
        helpers.write_index(home, entries)
    return home


class DropdownTest(unittest.TestCase):
    def test_no_height_shows_only_setup(self):
        card = card_of(helpers.new_home())
        self.assertEqual(card["dropdown"], {"setup": True, "setup_label": "Set up Vitruvian ›"})
        self.assertEqual(card["menu"]["items"], [{"id": "setup", "label": "Set up Vitruvian ›"}])

    def test_the_index_only(self):
        """D119: the waist line, the weight box with Save, Add a document, Open; no plan, phase or Coach."""
        card = card_of(home_with(scenarios.mockup()))
        dd = card["dropdown"]
        self.assertFalse(dd["setup"])
        self.assertEqual(dd["status"], "Waist: 3.1 in to your ideal")
        self.assertEqual(dd["weight"]["label"], "Log weight")
        self.assertTrue(dd["weight"]["placeholder"].startswith("Last "))
        self.assertIsNone(dd["checkin"], "no check-in due: no check-in line (D65)")
        self.assertIsNone(dd["held"])
        self.assertEqual(dd["add"], {"label": "Add a document"}, "never mistaken for adding a weight (D130)")
        self.assertEqual(dd["weight"]["save"], "Save")
        self.assertEqual(dd["open"], {"label": "Open Vitruvian ›"})
        for gone in ("week", "coach", "status_action"):
            self.assertNotIn(gone, dd)

    def test_the_first_check_in(self):
        card = card_of(home_with(scenarios.height_only()))
        dd = card["dropdown"]
        self.assertEqual(dd["status"], "Measure your waist to start")
        self.assertEqual(dd["checkin"], {"text": "Measure your waist to start ›"})
        self.assertTrue(card["bar"]["attention"])

    def test_a_later_check_in_due(self):
        dd = card_of(home_with(scenarios.one_checkin()), today=scenarios.d(-21))["dropdown"]
        self.assertTrue(dd["status"].startswith("Waist: "))
        self.assertEqual(dd["checkin"], {"text": "Check-in today · Start ›"})

    def test_a_pending_review_comes_after_the_index(self):
        home, rid = test_add.start_add(home_with(scenarios.mockup()))
        test_add.write_proposal(home, rid, test_add.LIPIDS)
        card = card_of(home)
        dd = card["dropdown"]
        self.assertEqual(dd["status"], "Waist: 3.1 in to your ideal")
        self.assertEqual(dd["held"], {"text": "5 values to check ›"})
        self.assertTrue(card["bar"]["attention"])

    def test_a_stop_flag_changes_nothing_here(self):
        home = home_with(scenarios.mockup() + test_notes.bp(2, 182, 95))
        dd = card_of(home)["dropdown"]
        self.assertEqual(dd["status"], "Waist: 3.1 in to your ideal")
        self.assertNotIn("Seek medical care", json.dumps(dd))


class BothActionableTest(unittest.TestCase):
    def test_a_review_and_a_due_check_in(self):
        """Both are links under the waist line."""
        home, rid = test_add.start_add(home_with(scenarios.height_only()))
        test_add.write_proposal(home, rid, test_add.LIPIDS)
        dd = card_of(home)["dropdown"]
        self.assertEqual(dd["checkin"], {"text": "Measure your waist to start ›"})
        self.assertEqual(dd["held"], {"text": "5 values to check ›"})


class MenuTest(unittest.TestCase):
    def test_the_rows_in_order(self):
        items = card_of(home_with(scenarios.mockup()))["menu"]["items"]
        self.assertEqual(
            [i["label"] for i in items],
            [
                "Log weight",
                "Start check-in",
                "Add a document",
                "Make a plan",
                "Ask your agent",
                "Your details",
                "Open Vitruvian",
                "Open data folder",
            ],
        )
        self.assertEqual(len({i["label"] for i in items}), len(items))


class WeightBoxTest(unittest.TestCase):
    def test_saved_line(self):
        home = home_with(scenarios.height_only())
        for days_ago, kg in ((2, "90"), (1, "91")):
            helpers.run(home, "log-weight", kg, "kg", today=scenarios.d(days_ago))
        out, _ = helpers.run(home, "--units", "metric", "log-weight", "92", "kg")
        self.assertEqual(out["saved"], "Saved · 7-day average 91.0 kg")


class SampleLayersTest(unittest.TestCase):
    def test_the_sample_has_every_dropdown_part(self):
        dst = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "s")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample-review"), dst)
        dd = card_of(dst)["dropdown"]
        for key in ("status", "weight", "held", "add", "open"):
            self.assertIsNotNone(dd[key], key)


if __name__ == "__main__":
    unittest.main()
