"""Round 63: "Nothing has changed since your plan was written." gained Rewrite plan ›, and beside the Plan tab's three
buttons the link was painted over the sentence. A result's way on now starts the next line when the two don't fit the
room side by side, with no dot left hanging, as VLinkedLine's does. Round 64: beside the buttons it was still a narrow
column; a result too long for one line there takes its own line under them, the sentence and its link on one line.
Offscreen, through tools/journey-bench.sh."""

import unittest

import scenarios
from test_plan_answered import passed_home
from test_seamless import HAS_SHELL, NEEDS, journey

# where the sentence and its link are painted, in the window
MEASURE = """
        { wait: "Make a plan" },
        function () { rig.click("Make a plan"); },
        { wait: "Nothing has changed" },
        function () {
            var r = rig.byName("plan-result-below");
            var actions = rig.byName("plan-actions");
            var link = r.children.filter(function (c) { return c.objectName === "result-link"; })[0];
            var said = r.children.filter(function (c) { return c.text === r.text && c.visible; })[0];
            var at = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0); };
            var s = at(said), l = at(link), box = at(r), row = at(actions);
            rig.say("link", link.text);
            var beside = rig.byName("plan-result");
            rig.say("below_alone", r.visible && (beside === null || !beside.visible));
            rig.say("under_buttons", box.y >= row.y + actions.height - 1 && Math.abs(box.x - row.x) < 1);
            rig.say("one_line", Math.abs(l.y - s.y) < 2);
            rig.say("apart", l.y >= s.y + said.height - 1 || l.x >= s.x + said.paintedWidth);
            rig.say("inside", l.x + link.width <= box.x + r.room + 1 && s.x + said.paintedWidth <= box.x + r.room + 1);
            rig.say("dot_at_an_end", r.children.some(function (c) {
                return c.text === "\\u00b7" && c.visible && at(c).y !== l.y;
            }));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ResultWrapsTest(unittest.TestCase):
    def test_the_way_on_never_paints_over_the_sentence(self):
        home, _ = passed_home()
        for width in (1100, 760):
            with self.subTest(width=width):
                m = journey(home, "plan", MEASURE, width=width, env={"VITRUVIAN_TODAY": scenarios.TODAY.isoformat()})
                self.assertEqual(m.get("link"), "Rewrite plan ›", m)
                self.assertEqual((m.get("below_alone"), m.get("under_buttons"), m.get("one_line")), ("true",) * 3, m)
                self.assertEqual(m.get("apart"), "true", m)
                self.assertEqual(m.get("inside"), "true", m)
                self.assertEqual(m.get("dot_at_an_end"), "false", m)


if __name__ == "__main__":
    unittest.main()
