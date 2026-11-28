"""A reading typed and not entered is kept on every way out of the check-in (round 30, M16; round 27 #24's last part).
A waist typed, then a click on Health, said "Your check-in so far is saved" with only the weight saved, and closing the
window saved nothing. Both now save it as Esc does, or name it as not saved. Offscreen, on the sample, with real keys
and clicks."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

TAB = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); },
        1200,
        function () { rig.say("on", rig.ci().site.id); rig.type("%s"); },
        600,
        function () { rig.click("Health"); },
        2500,
        function () { rig.say("view", panel.view); rig.say("notice", panel.notice); },
"""
CLOSE = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("on", rig.ci().site.id); rig.type("199.8"); },
        600,
        function () { rig.hide(); },
        2500,
        function () { rig.show(); },
        1500,
        function () { rig.say("notice", panel.notice); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LeaveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_tab_keeps_the_typed_waist(self):
        m = journey(sample(), "checkin", TAB % "36.3")
        self.assertEqual((m["on"], m["view"]), ("waist", "health"))
        self.assertEqual(m["saved_count"], "2")
        self.assertIn("saved_waist", m)
        self.assertEqual(m["notice"], "Your check-in so far is saved.")

    def test_one_that_doesnt_pass_is_named(self):
        m = journey(sample(), "checkin", TAB % "3")
        self.assertEqual(m["saved_count"], "1")
        # it waits for Start check-in, named with why (round 38, B-6)
        self.assertIn("Waist waits for you. Outside ", m["notice"])
        self.assertTrue(m["notice"].endswith("Start check-in to confirm or fix it."), m["notice"])

    def test_closing_the_window_keeps_it(self):
        m = journey(sample(), "checkin", CLOSE)
        self.assertEqual(m["on"], "weight")
        self.assertEqual(m["saved_count"], "1")
        self.assertIn("saved_weight", m)


if __name__ == "__main__":
    unittest.main()
