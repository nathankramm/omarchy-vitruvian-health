"""Round 63: "Nothing has changed since your plan was written." gained Rewrite plan ›, and beside the Plan tab's three
buttons the link was painted over the sentence. A result's way on now starts the next line when the two don't fit the
room side by side, with no dot left hanging, as VLinkedLine's does. Round 64: beside the buttons it was still a narrow
column; a result too long for one line there takes its own line under them, the sentence and its link on one line.
Round 77: "Nothing has changed" is a question in the box under the header now, so the line is measured on a refusal
with its way on: the agent the question would name isn't installed. Offscreen, through tools/journey-bench.sh."""

import os
import tempfile
import unittest

import scenarios
from test_plan_answered import passed_home
from test_seamless import HAS_SHELL, NEEDS, journey

# where the sentence and its link are painted, in the window
MEASURE = """
        { wait: "Make a plan" },
        function () { rig.click("Make a plan"); },
        { wait: "isn't installed" },
        function () {
            var r = rig.byName("plan-result-below");
            var actions = rig.byName("plan-actions");
            var link = rig.within(r, "result-link")[0];
            // the sentence's last line: its details, or its bold first words where it has no more
            var said = rig.within(r, "notice-details")[0] || rig.within(r, "notice-title")[0];
            var first = rig.within(r, "notice-title")[0];
            var at = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0); };
            var s = at(said), l = at(link), box = at(r), row = at(actions);
            rig.say("link", link.text);
            var beside = rig.byName("plan-result");
            rig.say("below_alone", r.visible && (beside === null || !beside.visible));
            rig.say("under_buttons", box.y >= row.y + actions.height - 1 && Math.abs(box.x - row.x) < 1);
            rig.say("one_line", Math.abs(l.y - s.y) < 2);
            // too long for one line, the link starts the next at the line's own left edge (VLinkedLine)
            rig.say("starts_line", l.y >= s.y + said.height - 1 && Math.abs(l.x - at(first).x) < 1);
            rig.say("apart", l.y >= s.y + said.height - 1 || l.x >= s.x + said.paintedWidth);
            rig.say("inside", l.x + link.width <= box.x + r.room + 1 && s.x + said.paintedWidth <= box.x + r.room + 1);
            var dots = [];
            rig.each(r, function (c) { if (c.text === "\\u00b7" && rig.shownChain(c)) dots.push(c); });
            rig.say("dot_at_an_end", dots.some(function (c) { return at(c).y !== l.y; }));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ResultWrapsTest(unittest.TestCase):
    def test_the_way_on_never_paints_over_the_sentence(self):
        home, _ = passed_home()
        # a stand-in folder with no agent in it: Claude isn't installed, and nothing is sent
        none = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        env = {"VITRUVIAN_TODAY": scenarios.TODAY.isoformat(), "VITRUVIAN_AGENT_BIN": none}
        for width in (1100, 760):
            with self.subTest(width=width):
                m = journey(home, "plan", MEASURE, width=width, env=env)
                self.assertEqual(m.get("link"), "Choose an agent ›", m)
                self.assertEqual((m.get("below_alone"), m.get("under_buttons")), ("true",) * 2, m)
                self.assertIn("true", (m.get("one_line"), m.get("starts_line")), m)
                self.assertEqual(m.get("apart"), "true", m)
                self.assertEqual(m.get("inside"), "true", m)
                self.assertEqual(m.get("dot_at_an_end"), "false", m)


if __name__ == "__main__":
    unittest.main()
