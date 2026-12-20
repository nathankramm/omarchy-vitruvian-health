"""Android is on (D198): one export made by Health Connect itself imported cleanly, so the D140 gate is
closed and both exports are offered wherever a person reads about them, from one switch the release
gate reads."""

import os
import re
import unittest

import helpers
from test_coach import text_of
from vitruvian import card, health_connect, verbs_add

NAMED = re.compile(r"Health Connect")
GATE = re.compile(r"^- \*\*D140 gate closed:\*\* [0-9]{4}-[0-9]{2}-[0-9]{2}, [^ .][^.]*\.$", re.MULTILINE)


class SwitchTest(unittest.TestCase):
    def test_the_switch_is_on(self):
        self.assertIs(health_connect.ENABLED, True)

    @unittest.skipUnless(helpers.DEV_REPO, "docs/decisions.md stays in the dev repo")
    def test_the_gate_is_closed_by_a_line(self):
        """D145: the date and the device, never the data."""
        self.assertRegex(text_of("docs", "decisions.md"), GATE)

    @unittest.skipUnless(helpers.DEV_REPO, "tools/release.sh stays in the dev repo")
    def test_the_gate_reads_the_same_switch(self):
        script = text_of("tools", "release.sh")
        self.assertIn("blob_has '^ENABLED = True$' python/vitruvian/health_connect.py", script)


class ShownTest(unittest.TestCase):
    def test_the_documents_name_it(self):
        for name in ("README.md", "CHANGELOG.md"):
            self.assertRegex(text_of(name), NAMED, name)

    def test_add_a_document_names_both(self):
        qml = text_of("qml", "views", "AddPicker.qml")
        # round 78: the line under the drop area names them, and the paragraph says Vitruvian reads an export itself
        self.assertIn("and Apple Health, Health Auto Export, Health Connect and WHOOP exports.", qml)
        self.assertIn("Vitruvian reads an export itself", qml)
        self.assertIn('"How to export Apple Health, Health Auto Export, Health Connect or WHOOP "', qml)

    def test_onboarding_says_where_each_value_comes_from(self):
        """Health Connect has no waist (D140): the sentence says the waist comes from an iPhone."""
        qml = text_of("qml", "views", "Onboarding.qml")
        self.assertIn("from your phone, and your waist from an iPhone.", qml)

    def test_both_views_offer_both_exports(self):
        out, _ = helpers.run(helpers.new_home(), "card")
        for key, last in (("exports", "pick it from Downloads below."), ("add_exports", "Add it from the list below.")):
            rows = out["onboarding"][key]
            self.assertEqual(
                [r["title"] for r in rows],
                [
                    "iPhone: Apple Health export (export.zip)",
                    "iPhone: Health Auto Export (JSON)",
                    "Android: Health Connect export (Health Connect.zip)",
                    "WHOOP: data export (the zip WHOOP emails you)",
                ],
            )
            self.assertEqual(rows[2]["steps"][-1], f"Drop Health Connect.zip on this window, or {last}")

    def test_the_steps_use_googles_menu_names(self):
        """support.google.com/android/answer/15323271, as Android 17's Health Connect shows them (D198)."""
        steps = " ".join(next(r for r in card.exports("add") if r["title"].startswith("Android"))["steps"])
        for words in (
            "Manage data → Backup and restore → Scheduled export",
            "Daily, Weekly or Monthly",
            "Health Connect.zip",
            "cloud drive",
            "LocalSend",
            "Super + Ctrl + S → Receive",
        ):
            self.assertIn(words, steps)

    def test_definitions_name_it_where_it_brings_a_value(self):
        groups = helpers.run(helpers.new_home(), "card")[0]["reference"]["groups"]
        refs = {r["id"]: r for g in groups for r in g["rows"]}
        self.assertIn("Health Connect", refs["steps"]["comes_from"])
        self.assertNotIn("Health Connect", refs["waist"]["comes_from"])

    def test_a_refusal_names_both(self):
        doc = os.path.join(os.environ["VITRUVIAN_HOME"], "scan.tiff")
        os.makedirs(os.path.dirname(doc), exist_ok=True)
        with open(doc, "w", encoding="utf-8") as f:
            f.write("x")
        out, code = helpers.run(helpers.new_home(), "add", doc)
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], verbs_add.NOT_READ)
        self.assertIn("ZIP files", out["error"])


if __name__ == "__main__":
    unittest.main()
