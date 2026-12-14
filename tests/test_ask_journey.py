"""Ask your agent in the real window (D524): beside Add a document on every tab, on its second row at half width; a
click asks first under the header (round 69, tests/test_agent_confirm_window.py), its Ask runs `ask`, and what
happened, or why nothing opened, says so under the header. Nothing is launched: the bench runs every launch dry."""

import json
import os
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample

OPENED = "Claude is open in a terminal with your record. Ask it anything there."
PLAN_RUNNING = "A plan is being made in your agent's terminal."

# the place of Add a document's and Ask your agent's buttons, and of the tab row, in the window
WHERE = """
        function () {
            function at(text) {
                var t = rig.byText(text, true);
                if (t === null || !t.visible) return "none";
                var p = t.mapToItem(null, 0, 0);
                return Math.round(p.x) + "," + Math.round(p.y) + "," + Math.round(t.width) + "," + Math.round(t.height);
            }
            rig.say("add_at", at("Add a document"));
            rig.say("ask_at", at("Ask your agent"));
            rig.say("body_at", at("Body"));
        },
"""


def where(suffix):
    return (
        WHERE.replace('"add_at"', f'"add{suffix}"')
        .replace('"ask_at"', f'"ask{suffix}"')
        .replace('"body_at"', f'"body{suffix}"')
    )


def box(text):
    x, y, w, h = (int(n) for n in text.split(","))
    return x, y, w, h


def with_plan_running(data):
    """A plan on its way: Make a plan's own request, just written."""
    with open(os.path.join(data, "request.json"), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "kind": "coach", "request_id": "R67JOURNEYPLAN00000000000", "watch": False}, f)
    return data


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EveryTabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_beside_add_on_every_tab(self):
        steps = "2000,"
        for tab in ("Body", "Health", "Plan", "Records"):
            # the bench prints lower-case keys only
            steps += f'function () {{ rig.click("{tab}", true); }}, 800,' + where(f"_{tab.lower()}")
        m = journey(self.data, "body", steps)
        for tab in ("Body", "Health", "Plan", "Records"):
            with self.subTest(tab=tab):
                add, ask = box(m[f"add_{tab.lower()}"]), box(m[f"ask_{tab.lower()}"])
                self.assertEqual(add[1], ask[1], m)
                self.assertGreater(ask[0], add[0] + add[2], m)

    def test_one_row_at_1100(self):
        m = journey(self.data, "body", "2000," + WHERE)
        add, ask, body = box(m["add_at"]), box(m["ask_at"]), box(m["body_at"])
        self.assertEqual(ask[1], body[1], m)
        self.assertLessEqual(ask[0] + ask[2], 1100, m)
        self.assertGreater(add[0], body[0] + body[2], m)

    def test_their_own_row_at_760(self):
        m = journey(self.data, "body", "2000," + WHERE, width=760)
        add, ask, body = box(m["add_at"]), box(m["ask_at"]), box(m["body_at"])
        self.assertEqual(add[1], ask[1], m)
        self.assertGreater(ask[1], body[1] + body[3] - 1, m)
        self.assertLessEqual(ask[0] + ask[2], 760, m)

    def test_ask_opens_the_agent(self):
        steps = """
        2000,
        function () { rig.click("Ask your agent", true); },
        { until: function () { var g = rig.byName("agent-confirm-go"); return g !== null && rig.shownChain(g); } },
        function () { rig.say("before", rig.verbs("ask")); rig.clickItem(rig.byName("agent-confirm-go")); }, 1500,
        function () {
            rig.say("asked", rig.verbs("ask"));
            var n = rig.byName("notice");
            rig.say("notice", n ? n.text : "");
            rig.say("link", rig.byText("Choose an agent ›", true) !== null);
        },
        """
        m = journey(self.data, "health", steps)
        self.assertEqual((m["before"], m["asked"]), ("0", "1"), m)
        self.assertEqual(m["notice"], OPENED, m)
        self.assertEqual(m["link"], "false", m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class RefusedTest(unittest.TestCase):
    def test_while_a_plan_is_made(self):
        steps = """
        2000,
        function () { rig.click("Ask your agent", true); }, 1500,
        function () { var n = rig.byName("notice"); rig.say("notice", n ? n.text : ""); },
        """
        m = journey(with_plan_running(sample()), "records", steps)
        self.assertEqual(m["notice"], PLAN_RUNNING, m)

    def test_no_agent_set_offers_the_list(self):
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        steps = """
        2000,
        function () { rig.click("Ask your agent", true); }, 1500,
        function () {
            var n = rig.byName("notice");
            rig.say("notice", n ? n.text : "");
            rig.click("Choose an agent ›", true);
        }, 800,
        """
        m = journey(sample(), "plan", steps, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertEqual(m["notice"], "No default agent is set.", m)
        self.assertIn("omarchy-shell omarchy.agents open", " ".join(m["opened"]))

    def test_the_bar_menus_refusal_under_the_header(self):
        """The bar's Ask your agent opens the window on its question, as BarWidget sends it (round 69): refused, the
        window's own words are said under the header, with the way on."""
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        payload = json.dumps({"units": "us", "confirm": "ask"})
        steps = f"""
        2000,
        function () {{ panel.open({json.dumps(payload)}); }}, 1500,
        function () {{
            var n = rig.byName("notice");
            rig.say("notice", n ? n.text : "");
            rig.say("link", rig.byText("Choose an agent ›", true) !== null);
            rig.say("view", panel.view);
        }},
        """
        m = journey(sample(), "body", steps, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertEqual((m["notice"], m["link"]), ("No default agent is set.", "true"), m)

    def test_not_offered_before_a_height(self):
        steps = """
        2000,
        function () {
            var ask = rig.byText("Ask your agent", true);
            rig.say("ask", ask !== null && ask.visible);
        },
        """
        m = journey("-", "", steps)
        self.assertEqual(m["ask"], "false", m)


class BarMenuTest(unittest.TestCase):
    """The bar's row opens the window on Ask your agent's question (round 69): it never runs `ask` itself."""

    def test_the_row_opens_the_question(self):
        with open(os.path.join(helpers.REPO, "qml", "BarWidget.qml"), encoding="utf-8") as f:
            bar = f.read()
        self.assertRegex(bar, r'else if \(id === "ask"\)\s+root\.openWindow\("", "ask"\);')
        self.assertNotIn('barEngine.run(["ask"', bar)


if __name__ == "__main__":
    unittest.main()
