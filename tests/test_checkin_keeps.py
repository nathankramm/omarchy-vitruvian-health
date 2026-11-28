"""A confirmed check-in site is never dropped (round 25, review #8), and a site that isn't saved makes the save fail,
naming it. Before, waist 40 in, Enter twice, Up, Tab, neck and Esc said "Your check-in is saved." with only the neck in
the record. Since round 42 (B1: an answer belongs to one exact reading) looking back sets the answer aside: Tab leaves
the site as it was, its answer put back, and the save has it."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

# Weight skipped, a 40 in waist kept through its question, then Up to look back and Tab to return
LOOK_BACK = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.tab(); },
        800,
        function () { rig.type("40"); rig.enter(); },
        1200,
        function () { rig.say("ask", rig.ci().message); rig.enter(); },
        1200,
        function () { rig.say("after_keep", rig.ci().site.id); rig.key(Qt.Key_Up); },
        800,
        function () {
            rig.say("reopened", rig.ci().site.id);
            rig.say("kept", rig.ci().confirmedSites().join(","));
            rig.tab();
        },
        800,
        function () { rig.say("back_on", rig.ci().site.id); rig.type("16.5"); rig.enter(); },
        1200,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LookingBackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_the_waist_stays_confirmed_and_saved(self):
        m = journey(
            self.data,
            "checkin",
            LOOK_BACK + 'function () { rig.esc(); }, 2500, function () { rig.say("view", panel.view); },',
        )
        self.assertIn("Press Enter to keep it.", m["ask"])
        self.assertEqual((m["after_keep"], m["reopened"], m["back_on"]), ("neck", "waist", "neck"))
        # the reopen set the answer aside, and Tab put it back
        self.assertNotIn("waist", m["kept"].split(","))
        self.assertIn("saved_waist", m)
        self.assertIn("saved_neck", m)

    def test_a_site_not_saved_fails_the_save_and_is_named(self):
        """The engine refuses a site the window forgot to confirm: the save says so and stays on it."""
        steps = (
            LOOK_BACK
            + """
        function () { rig.ci().confirmed = []; rig.esc(); },
        2500,
        function () {
            rig.say("view", panel.view);
            rig.say("message", rig.ci() ? rig.ci().message : "");
            rig.say("on", rig.ci() && rig.ci().site ? rig.ci().site.id : "");
        },
"""
        )
        m = journey(self.data, "checkin", steps)
        self.assertEqual(m["view"], "checkin")
        self.assertIn("Waist was not saved", m["message"])
        self.assertEqual(m["on"], "waist")
        self.assertNotIn("saved_waist", m)
        self.assertIn("saved_neck", m)


if __name__ == "__main__":
    unittest.main()
