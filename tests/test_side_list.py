"""Round 35, G-8, through the real window with a real click: in a check-in the side list looked clickable but did
nothing on a site not yet entered; only Down, six times, reached it."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_seamless import HAS_SHELL, NEEDS, journey, sample


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SideListTest(unittest.TestCase):
    def test_a_site_not_yet_entered_opens_with_a_click(self):
        steps = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("first", rig.ci().site.id); rig.clickItem(rig.byName("site-biceps_flexed")); }, 600,
        function () { rig.say("on", rig.ci().site.id); rig.type("14.4"); rig.key(Qt.Key_Right); rig.type("14.5");
                      rig.enter(); }, 1500,
        function () { rig.say("then", rig.ci().site ? rig.ci().site.id : "");
                      rig.say("kept", JSON.stringify(rig.ci().done.biceps_flexed)); rig.say("msg", rig.ci().message); },
        """
        m = journey(sample(), "checkin", steps)
        self.assertEqual(m["first"], "weight", m)
        self.assertEqual(m["on"], "biceps_flexed")
        self.assertIn("14.4", m["kept"], m)
        self.assertNotEqual(m["then"], "biceps_flexed")


if __name__ == "__main__":
    unittest.main()
