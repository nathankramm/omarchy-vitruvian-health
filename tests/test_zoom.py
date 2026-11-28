"""Ctrl + and Ctrl − zoom the window (round 32, the owner's 2026-11-14 ask for 0.1.0): Ctrl = (and Ctrl +) a step of
10% in, Ctrl − a step out, Ctrl 0 back to 100%, from 80% to 150%, remembered across restarts in Vitruvian's own
settings (preferences.json). Every text size and spacing in the window goes through Style and zoom.js; the bar, its
dropdown, the hover card and both PDFs keep their size."""

import glob
import json
import os
import re
import shutil
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian import prefs, reference

WINDOW_ONLY_NOT = {"BarWidget.qml", "BarDropdown.qml", "QuickView.qml", "Engine.qml"}
SIZES = "caption|bodySmall|body|subtitle|title|heading|display|displayLarge|iconSmall|icon|iconLarge"
# a Style size read bare, not through Zoom.px(item, …)
BARE = re.compile(rf"(?<!Zoom\.px\()(?<!, )\bStyle\.(?:spacing\.[A-Za-z]+|font\.(?:{SIZES})\b|space\()")


def zoom(home, *how):
    out = None
    for h in how:
        out, code = helpers.run(home, "zoom", h)
        assert code == 0, out
    return out


class TheVerbTest(unittest.TestCase):
    def test_each_step_and_its_ends(self):
        home = helpers.new_home()
        self.assertEqual(zoom(home, "in")["zoom"], 1.1)
        self.assertEqual(zoom(home, "in", "in", "in", "in", "in")["zoom"], 1.5)
        self.assertEqual(zoom(home, "in")["zoom"], 1.5)
        self.assertEqual(zoom(home, "reset")["zoom"], 1.0)
        self.assertEqual(zoom(home, "out", "out")["zoom"], 0.8)
        self.assertEqual(zoom(home, "out")["zoom"], 0.8)

    def test_it_is_remembered_in_vitruvians_own_settings(self):
        home = helpers.new_home()
        zoom(home, "in", "in")
        with open(os.path.join(home, prefs.FILE), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"zoom_percent": 120})
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["zoom"], 1.2)

    def test_reset_leaves_nothing_saved(self):
        home = helpers.new_home()
        zoom(home, "in", "reset")
        with open(os.path.join(home, prefs.FILE), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {})

    def test_a_value_off_the_steps_reads_as_100(self):
        home = helpers.new_home()
        os.makedirs(home, mode=0o700)
        with open(os.path.join(home, prefs.FILE), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": 300}, f)
        self.assertEqual(helpers.run(home, "card")[0]["zoom"], 1.0)

    def test_the_card_with_no_folder_is_100_and_creates_nothing(self):
        home = os.path.join(helpers.new_home(), "never")
        self.assertEqual(helpers.run(home, "card")[0]["zoom"], 1.0)
        self.assertFalse(os.path.exists(home))

    def test_anything_else_is_refused(self):
        out, code = helpers.run(helpers.new_home(), "zoom", "150")
        self.assertNotEqual(code, 0, out)


class TheWindowFilesTest(unittest.TestCase):
    def test_every_size_in_the_window_is_zoomed(self):
        for path in sorted(glob.glob(f"{helpers.REPO}/qml/*.qml") + glob.glob(f"{helpers.REPO}/qml/views/*.qml")):
            if os.path.basename(path) in WINDOW_ONLY_NOT:
                continue
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with self.subTest(file=os.path.basename(path)):
                self.assertEqual([m.group(0) for m in BARE.finditer(text)], [])

    def test_the_bar_its_dropdown_and_the_hover_card_never_zoom(self):
        for name in ("BarWidget.qml", "BarDropdown.qml", "QuickView.qml"):
            with open(f"{helpers.REPO}/qml/{name}", encoding="utf-8") as f:
                self.assertNotIn("zoom", f.read().lower(), name)

    def test_the_window_names_its_zoom_and_its_keys(self):
        with open(f"{helpers.REPO}/qml/Panel.qml", encoding="utf-8") as f:
            text = f.read()
        # the saved zoom, held to the largest step the tab shows whole (round 33, M22; round 35, M16: a tab that wraps
        # says how narrow it goes), below 100% too, to the smallest step (round 38, M24), and painted an event-loop
        # turn after it is asked for, so the Plan tab can set its hidden layouts down first (round 34b)
        self.assertIn(
            "readonly property real zoomWanted: Math.min(zoomed.zoomSaved, zoomed.fitStep !== null ? "
            "zoomed.fitStep.zoom : (zoomed.steps.length > 0 ? zoomed.steps[0].zoom : 1))",
            text,
        )
        self.assertIn("viewLoader.item.fitWidth", text)
        self.assertIn("onTriggered: zoomed.vitruvianZoom = zoomed.zoomWanted", text)
        for keys in ('["Ctrl+=", "Ctrl++", "Ctrl+Shift+=", "Ctrl+Shift++"]', '["Ctrl+-"]', '"Ctrl+0"'):
            self.assertIn(keys, text)


class DefinitionsTest(unittest.TestCase):
    def test_definitions_names_the_keys_in_one_line(self):
        card, _ = helpers.run(helpers.new_home(), "card")
        self.assertEqual(card["reference"]["keys"], reference.KEYS)
        self.assertEqual(reference.KEYS.count("\n"), 0)
        self.assertIn("Ctrl +", reference.KEYS)
        self.assertIn("Ctrl −", reference.KEYS)
        self.assertIn("Ctrl 0", reference.KEYS)


class ThePdfsKeepTheirSizeTest(unittest.TestCase):
    def test_the_plan_page_is_the_same_at_150(self):
        from test_plan_pdf import printed, sample_home

        home = sample_home()
        before = printed(home)
        with open(os.path.join(home, prefs.FILE), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": 150}, f)
        self.assertEqual(printed(home), before)


KEYS = """
        function () { panel.go("body"); }, 1500,
        function () {
            var t = null;
            rig.each(rig.win.contentItem, function (it) {
                if (t === null && it.font !== undefined && it.text === "Plan") t = it;
            });
            rig.say("px_100", t ? t.font.pixelSize : -1);
        },
        function () { rig.key(Qt.Key_Equal, Qt.ControlModifier); }, 1500,
        function () { rig.say("after_eq", panel.card.zoom); },
        function () { rig.key(Qt.Key_Plus, Qt.ControlModifier | Qt.ShiftModifier); }, 1500,
        function () {
            var t = null;
            rig.each(rig.win.contentItem, function (it) {
                if (t === null && it.font !== undefined && it.text === "Plan") t = it;
            });
            rig.say("after_plus", panel.card.zoom); rig.say("px_120", t ? t.font.pixelSize : -1);
        },
        function () { rig.key(Qt.Key_Minus, Qt.ControlModifier); }, 1500,
        function () { rig.say("after_minus", panel.card.zoom); },
        function () { rig.key(Qt.Key_0, Qt.ControlModifier); }, 1500,
        function () { rig.say("after_zero", panel.card.zoom); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheKeysTest(unittest.TestCase):
    def test_each_key_in_the_real_window(self):
        data = sample()
        m = journey(data, "body", KEYS)
        got = {k: m.get(k) for k in ("after_eq", "after_plus", "after_minus", "after_zero")}
        self.assertEqual(got, {"after_eq": "1.1", "after_plus": "1.2", "after_minus": "1.1", "after_zero": "1"})
        self.assertEqual(int(m["px_120"]), round(int(m["px_100"]) * 1.2))
        shutil.rmtree(data)


if __name__ == "__main__":
    unittest.main()
