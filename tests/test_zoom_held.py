"""Round 35, M16 (F-3): the zoom was capped at the window's width ÷ 630, so a 150% person dropped to 100% whenever the
agent's terminal tiled beside the window (about 621 px), and Ctrl + did nothing while the saved zoom kept climbing.
A tab that wraps (Plan, Definitions) keeps the saved zoom down to 420 px a step; elsewhere the zoom is held to the
largest step the tab shows whole, one line says so, Ctrl + changes nothing it can't show, and Ctrl − goes below what
is shown. Offscreen, with real keys."""

import json
import os
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample


class EngineTest(unittest.TestCase):
    def test_a_step_is_set_by_its_percent(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "zoom", "set", "90")
        self.assertEqual((code, out["zoom"]), (0, 0.9))
        out, code = helpers.run(home, "zoom", "set", "95", check=False)
        self.assertNotEqual(code, 0)
        card, _ = helpers.run(home, "card")
        self.assertEqual([s["text"] for s in card["zoom_steps"] if not s["fit_only"]][:3], ["80%", "90%", "100%"])
        # the steps only a narrow window holds, never set (round 40, F-6)
        self.assertEqual([s["text"] for s in card["zoom_steps"] if s["fit_only"]], ["60%", "70%"])
        out, code = helpers.run(home, "zoom", "set", "70", check=False)
        self.assertNotEqual(code, 0)
        self.assertIn("{held}", card["zoom_held"])


STEPS = """
        function () { panel.go("body"); }, 2000,
        function () { var l = rig.byName("zoom-held"); rig.say("body_line", l ? l.text : ""); },
        function () { rig.key(Qt.Key_Equal, Qt.ControlModifier); }, 1500,
        function () { rig.say("after_plus", panel.card.zoom); },
        function () { panel.go("plan"); }, 2500,
        function () {
            rig.say("plan_line", rig.byName("zoom-held") ? "shown" : "");
            rig.say("plan_zoom", rig.view().zoomScope.vitruvianZoom);
        },
        function () { panel.go("body"); }, 1500,
        function () { rig.key(Qt.Key_Minus, Qt.ControlModifier); }, 1500,
        function () { rig.say("after_minus", panel.card.zoom); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class HeldTest(unittest.TestCase):
    def test_held_said_and_kept_honest(self):
        data = sample()
        with open(os.path.join(data, "preferences.json"), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": 150}, f)
        m = journey(data, "body", STEPS, width=640)
        self.assertEqual(m["body_line"], "Zoom held at 100% on this tab: make the window larger to see 150%.")
        self.assertEqual(m["after_plus"], "1.5")
        self.assertEqual((m["plan_line"], m["plan_zoom"]), ("", "1.5"))
        self.assertEqual(m["after_minus"], "0.9")


SHORT = """
        3000,
        function () {
            var v = rig.view();
            var l = rig.byName("zoom-held");
            rig.say("short_zoom", Math.round(100 * v.zoomScope.vitruvianZoom));
            rig.say("short_height", Math.round(v.height));
            rig.say("short_line", l && l.visible ? l.text : "");
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ShortTileTest(unittest.TestCase):
    """Round 38, F-3: in a 640 x 346 quarter tile at 150% the Plan tab had no height left, and nothing said why."""

    def test_a_short_tile_holds_the_zoom_and_keeps_the_view_room(self):
        data = sample()
        with open(os.path.join(data, "preferences.json"), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": 150}, f)
        m = journey(data, "plan", SHORT, width=640, height=346)
        self.assertLessEqual(int(m["short_zoom"]), 120, m)
        self.assertGreaterEqual(int(m["short_height"]), 100, m)
        self.assertTrue(m["short_line"].startswith("Zoom held at "), m)


FOOTER = """
        { until: function () { var l = rig.byName("zoom-held"); return l !== null && l.visible; }, tries: 100 },
        function () {
            var held = rig.byName("zoom-held");
            var link = rig.byName("footer-link");
            // before it had a name: the link by its words
            rig.each(rig.win.contentItem, function (it) {
                if (!link && it.text === "Definitions \u203a" && it.visible) link = it;
            });
            var a = held.mapToItem(null, 0, 0), b = link.mapToItem(null, 0, 0);
            var across = a.x >= b.x + link.width || b.x >= a.x + held.width;
            var apart = across || a.y >= b.y + link.height || b.y >= a.y + held.height;
            rig.say("apart", apart);
            rig.say("inside", a.x + held.width <= rig.win.width + 1);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FooterTest(unittest.TestCase):
    """Round 65, A1: at a small window "Definitions ›" and the held zoom's line were drawn one over the other."""

    def test_the_link_and_the_held_zoom_never_overlap(self):
        data = sample()
        with open(os.path.join(data, "preferences.json"), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": 150}, f)
        # a short Plan tile held the zoom and drew the two over each other (560 x 346, as a quarter of a small screen)
        for view, width, height in (("body", 640, None), ("plan", 560, 346)):
            with self.subTest(view=view, width=width):
                m = journey(data, view, FOOTER, width=width, height=height)
                self.assertEqual((m.get("apart"), m.get("inside")), ("true", "true"), m)


if __name__ == "__main__":
    unittest.main()
