"""Ask your agent and Make a plan ask first in the real window (round 69, the marketplace review of 0.1.14): a click,
or the bar menu's row, shows one line under the header naming the agent, what it gets and who else receives it; only
its link runs the job, and Cancel, closing the window or a minute without a click run nothing and write nothing.
Offscreen, with real clicks; every launch runs dry."""

import json
import os
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample, without_plans

OPENED = "Claude is open in a terminal with your record. Ask it anything there."
ANTHROPIC = "Claude sends it to Anthropic, unless you set Claude up with another provider."
SHOWN = '{ until: function () { var c = rig.byName("agent-confirm"); return c !== null && rig.shownChain(c); } },'
GONE = '{ until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },'
ASK = 'function () { rig.click("Ask your agent", true); },' + SHOWN
SAY = """
        function () {
            var c = rig.byName("agent-confirm");
            rig.say("text", c !== null && rig.shownChain(c) ? c.text : "");
            rig.say("asked", rig.verbs("ask"));
            rig.say("questions", rig.verbs("ask-confirm"));
            rig.say("plans", rig.verbs("coach"));
            rig.say("notice", "[" + panel.notice + "]");
        },
"""
# where the question's words and its two links are painted, in the window
PLACES = """
        function () {
            var c = rig.byName("agent-confirm");
            var at = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0); };
            var go = c.children.filter(function (k) { return k.text === "Ask ›"; })[0];
            var no = c.children.filter(function (k) { return k.text === "Cancel"; })[0];
            var said = c.children.filter(function (k) { return k.text === c.text; })[0];
            var box = at(c), g = at(go), n = at(no), s = at(said);
            rig.say("links_together", Math.abs(g.y - n.y) < 2 && n.x > g.x + go.width);
            rig.say("links_under", g.y >= s.y + said.height - 1);
            rig.say("inside", n.x + no.width <= rig.win.width && s.x + said.paintedWidth <= box.x + c.width + 1);
            rig.say("under_header", box.y > at(rig.byText("Ask your agent", true)).y);
        },
"""


def kept():
    """Where the bench leaves its copy of the record: `<keep>.data`."""
    return os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "work")


def briefed(keep):
    """Whether the run wrote the ask brief, or opened Ask's folder."""
    data = keep + ".data"
    return os.path.exists(os.path.join(data, "ask-brief.json")) or os.path.exists(os.path.join(data, "ask.json"))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class AskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_click_asks_and_writes_nothing(self):
        keep = kept()
        m = journey(self.data, "health", "2000," + ASK + SAY, env={"KEEP_WORK": keep})
        self.assertTrue(m["text"].startswith("Ask Claude? It gets your whole record: your height and age, "), m)
        self.assertTrue(m["text"].endswith(ANTHROPIC), m)
        self.assertEqual((m["asked"], m["questions"], m["notice"]), ("0", "1", "[]"), m)
        self.assertFalse(briefed(keep))

    def test_ask_opens_the_agent(self):
        keep = kept()
        steps = "2000," + ASK + 'function () { rig.click("Ask ›", true); },' + GONE + "1500," + SAY
        m = journey(self.data, "health", steps, env={"KEEP_WORK": keep})
        # the question came first: one click on Ask your agent opened the agent before round 69
        self.assertNotIn("miss", m)
        self.assertEqual((m["asked"], m["text"], m["notice"]), ("1", "", f"[{OPENED}]"), m)
        self.assertTrue(briefed(keep))

    def test_cancel_opens_nothing(self):
        keep = kept()
        steps = "2000," + ASK + 'function () { rig.click("Cancel", true); },' + GONE + "1500," + SAY
        m = journey(self.data, "body", steps, env={"KEEP_WORK": keep})
        self.assertEqual((m["asked"], m["text"], m["notice"]), ("0", "", "[]"), m)
        self.assertFalse(briefed(keep))

    def test_closing_the_window_opens_nothing(self):
        keep = kept()
        steps = "2000," + ASK + "function () { rig.closeWindow(); }, 800, function () { rig.show(); }, 2000," + SAY
        m = journey(self.data, "body", steps, env={"KEEP_WORK": keep})
        self.assertEqual((m["asked"], m["text"]), ("0", ""), m)
        self.assertFalse(briefed(keep))

    def test_a_minute_without_a_click_opens_nothing(self):
        keep = kept()
        steps = "2000," + ASK + "{ ms: 55000 }," + SAY.replace('"text"', '"at_55"') + "{ ms: 7000 }," + SAY
        m = journey(self.data, "body", steps, env={"KEEP_WORK": keep})
        self.assertTrue(m["at_55"].startswith("Ask Claude?"), m)
        self.assertEqual((m["asked"], m["text"]), ("0", ""), m)
        self.assertFalse(briefed(keep))

    def test_the_bar_menus_row_asks_the_same(self):
        payload = json.dumps({"units": "us", "confirm": "ask"})
        steps = f"2000, function () {{ panel.open({json.dumps(payload)}); }}," + SHOWN + SAY
        m = journey(self.data, "body", steps)
        self.assertTrue(m["text"].startswith("Ask Claude? It gets your whole record:"), m)
        self.assertEqual((m["asked"], m["questions"]), ("0", "1"), m)

    def test_a_hosted_agent_names_no_provider(self):
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        with open(agent, "w", encoding="utf-8") as f:
            f.write("opencode\n")
        m = journey(self.data, "body", "2000," + ASK + SAY, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertTrue(m["text"].startswith("Ask OpenCode? "), m)
        self.assertTrue(m["text"].endswith("If OpenCode uses a hosted model, that provider receives it."), m)

    def test_its_links_start_a_line_together_inside_the_window(self):
        for width in (1100, 760):
            with self.subTest(width=width):
                m = journey(self.data, "body", "2000," + ASK + PLACES, width=width)
                self.assertNotIn("miss", m)
                for key in ("links_together", "links_under", "inside", "under_header"):
                    self.assertEqual(m[key], "true", (key, m))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = without_plans(sample())

    def test_make_a_plan_asks_then_makes_it(self):
        steps = (
            '{ wait: "Make a plan" }, function () { rig.click("Make a plan", true); },'
            + SHOWN
            + SAY.replace('"text"', '"asked_text"').replace('"plans"', '"plans_before"')
            + 'function () { rig.click("Make a plan ›", true); }, { wait: "is writing your plan" },'
            + SAY
        )
        m = journey(self.data, "plan", steps)
        self.assertNotIn("miss", m)
        self.assertTrue(m["asked_text"].startswith("Make a plan with Claude? It gets a summary of your record:"), m)
        self.assertTrue(m["asked_text"].endswith(ANTHROPIC), m)
        self.assertEqual((m["plans_before"], m["plans"], m["text"]), ("0", "1", ""), m)

    def test_the_bar_menus_row_asks_the_same(self):
        payload = json.dumps({"view": "plan", "units": "us", "confirm": "coach"})
        steps = f"2000, function () {{ panel.open({json.dumps(payload)}); }}," + SHOWN + SAY
        m = journey(self.data, "body", steps)
        self.assertTrue(m["text"].startswith("Make a plan with Claude?"), m)
        self.assertEqual(m["plans"], "0", m)


if __name__ == "__main__":
    unittest.main()
