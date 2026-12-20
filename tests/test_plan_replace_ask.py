"""Round 77, item 93: Make a plan when nothing had changed since the plan was written said so beside the buttons, with
Rewrite plan ›, and wrote nothing. It now asks in the box under the header, as every choice does (round 70): "Nothing
has changed since your plan was written." in bold, "Write a new plan anyway? It replaces the one you have now.", then
Write a new plan, which goes on as Rewrite plan › does (Make a plan's own question next), and Keep this plan, which
changes nothing. Esc, closing the window and a minute without a click keep it too; Your setup changing takes the
question away (tests/test_ask_set_days_window.py). Offscreen, real clicks and keys, 1100 and 760 px, dark and light;
every launch dry."""

import filecmp
import os
import unittest

import scenarios
from test_agent_confirm_window import GONE, SHOWN, kept
from test_plan_answered import passed_home
from test_seamless import HAS_SHELL, NEEDS, journey

TITLE = "Nothing has changed since your plan was written."
DETAILS = "Write a new plan anyway? It replaces the one you have now."
TODAY = {"VITRUVIAN_TODAY": scenarios.TODAY.isoformat()}
CLICK = '{ wait: "Make a plan" }, 1500, function () { rig.clickItem(rig.byName("plan-make")); },' + SHOWN
GO = 'function () { rig.clickItem(rig.byName("agent-confirm-go")); },'
KEEP = 'function () { rig.clickItem(rig.byName("agent-confirm-cancel")); },'
# Make a plan's own question, the one Rewrite plan › asks
ASKED = '{ until: function () { return panel.agentConfirm !== null && panel.agentConfirm.job === "coach"; } },'
SAY = """
        function () {
            var c = rig.byName("agent-confirm");
            rig.say("text", c !== null && rig.shownChain(c) ? c.text : "");
            var asked = panel.agentConfirm;
            rig.say("job", asked !== null ? asked.job + "|" + asked.rewrite : "");
            rig.say("questions", rig.verbs("coach-confirm"));
            rig.say("plans", rig.verbs("coach"));
        },
"""
# the box, its words and its two buttons, where they are painted
LOOK = """
        function () {
            var c = rig.byName("agent-confirm");
            var at = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0); };
            var title = rig.byName("prompt-title"), said = rig.byName("prompt-details");
            var go = rig.byName("agent-confirm-go"), no = rig.byName("agent-confirm-cancel");
            var tab = rig.byText("Plan", true).parent;
            var box = at(c), g = at(go), n = at(no), s = at(said);
            rig.say("title", title.text);
            rig.say("bold", title.font.bold);
            rig.say("details", said.text);
            rig.say("go", go.text + "|" + go.selected);
            rig.say("cancel", no.text + "|" + no.selected);
            rig.say("same_accent", tab.selected && String(c.border.color) === String(tab.border.color));
            rig.say("make_selected", rig.byName("plan-make").selected);
            rig.say("links_together", Math.abs(g.y - n.y) < 2 && n.x > g.x + go.width);
            rig.say("links_under", g.y >= s.y + said.height - 1);
            rig.say("inside", n.x + no.width <= box.x + c.width && s.x + said.paintedWidth <= box.x + c.width + 1
                && box.x + c.width <= rig.win.width);
            rig.say("under_header", box.y > at(tab).y + tab.height);
            var beside = rig.byName("plan-result"), below = rig.byName("plan-result-below");
            rig.say("result_line", (beside !== null && rig.shownChain(beside) && beside.text !== "")
                || (below !== null && rig.shownChain(below)));
        },
"""


def unchanged(test, home, keep):
    """The plan and its request as they were: nothing written, nothing removed."""
    data = keep + ".data"
    for name in ("request.json", "plan-check.json", "plan-brief.json"):
        with test.subTest(name=name):
            test.assertTrue(filecmp.cmp(os.path.join(home, name), os.path.join(data, name), shallow=False), name)
    plans = os.path.join(home, "plans")
    test.assertEqual(sorted(os.listdir(plans)), sorted(os.listdir(os.path.join(data, "plans"))))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LookTest(unittest.TestCase):
    def test_the_box_at_both_widths_dark_and_light(self):
        home, _ = passed_home()
        for theme in ("dark", "light"):
            for width in (1100, 760):
                with self.subTest(theme=theme, width=width):
                    m = journey(home, "plan", CLICK + LOOK + SAY, width=width, env={**TODAY, "THEME": theme})
                    self.assertNotIn("miss", m)
                    self.assertEqual((m["title"], m["bold"], m["details"]), (TITLE, "true", DETAILS), m)
                    self.assertEqual((m["go"], m["cancel"]), ("Write a new plan|true", "Keep this plan|false"), m)
                    for key in ("same_accent", "make_selected", "links_together", "links_under", "inside"):
                        self.assertEqual(m[key], "true", (key, m))
                    self.assertEqual((m["under_header"], m["result_line"]), ("true", "false"), m)
                    self.assertEqual((m["text"], m["job"]), (f"{TITLE} {DETAILS}", "current|false"), m)
                    self.assertEqual((m["questions"], m["plans"]), ("1", "0"), m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WayOutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, _ = passed_home()

    def run_out(self, steps, width=1100, theme="dark"):
        keep = kept()
        env = {**TODAY, "THEME": theme, "KEEP_WORK": keep}
        m = journey(self.home, "plan", CLICK + steps + SAY, width=width, env=env)
        self.assertNotIn("miss", m)
        return m, keep

    def assert_kept(self, m, keep):
        self.assertEqual((m["text"], m["job"], m["plans"]), ("", "", "0"), m)
        unchanged(self, self.home, keep)

    def test_keep_this_plan_changes_nothing(self):
        for width, theme in ((1100, "dark"), (760, "light")):
            with self.subTest(width=width, theme=theme):
                m, keep = self.run_out(KEEP + GONE + "1500,", width, theme)
                self.assert_kept(m, keep)
                self.assertEqual(m["questions"], "1", m)

    def test_esc_keeps_it(self):
        m, keep = self.run_out("function () { rig.esc(); }," + GONE + "1500,")
        self.assert_kept(m, keep)

    def test_closing_the_window_keeps_it(self):
        m, keep = self.run_out("function () { rig.closeWindow(); }, 800, function () { rig.show(); }, 2000,")
        self.assert_kept(m, keep)

    def test_a_minute_without_a_click_keeps_it(self):
        m, keep = self.run_out("{ ms: 55000 }," + SAY.replace('"text"', '"at_55"') + "{ ms: 7000 },")
        self.assertEqual(m["at_55"], f"{TITLE} {DETAILS}", m)
        self.assert_kept(m, keep)

    def test_write_a_new_plan_goes_on_as_rewrite_plan_does(self):
        """Its next is Make a plan's own question, with Rewrite's flag; only that one's go-ahead writes the plan."""
        for width, theme in ((1100, "light"), (760, "dark")):
            with self.subTest(width=width, theme=theme):
                asked = SAY.replace('"text"', '"asked_text"').replace('"job"', '"asked_job"')
                steps = (
                    GO + ASKED + asked.replace('"plans"', '"plans_asked"') + GO + '{ wait: "is writing your plan" },'
                )
                m, _ = self.run_out(steps, width, theme)
                self.assertTrue(
                    m["asked_text"].startswith("Make a plan with Claude? It gets a summary of your record"), m
                )
                self.assertEqual((m["asked_job"], m["plans_asked"], m["questions"]), ("coach|true", "0", "2"), m)
                self.assertEqual(m["plans"], "1", m)

    def test_enter_takes_write_a_new_plan(self):
        asked = SAY.replace('"job"', '"asked_job"')
        m, keep = self.run_out(
            "function () { rig.enter(); }," + ASKED + asked + "600, function () { rig.esc(); }," + GONE
        )
        self.assertEqual((m["asked_job"], m["questions"]), ("coach|true", "2"), m)
        self.assert_kept(m, keep)


if __name__ == "__main__":
    unittest.main()
