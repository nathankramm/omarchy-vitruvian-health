"""A reading typed but not entered is saved on "Save what's done and stop", or named as not saved (round 28, review
#24): before, a waist typed as 36.3 was dropped under "Your check-in is saved.". Offscreen, on the sample, through
tools/journey-bench.sh with real keys and a real click."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

WEIGHT_THEN_TYPED_WAIST = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); },
        1200,
        function () { rig.say("on", rig.ci().site.id); rig.type("%s"); },
        400,
        function () { rig.clickItem(rig.byName("checkin-stop")); },
        2500,
        function () { rig.say("notice", panel.result ? panel.result.text : ""); },
"""


# round 33, M16: Tab after a typed reading keeps it, as Enter does; Tab through every site saved nothing
TYPED_THEN_TAB = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.tab(); },
        1500,
        function () { rig.say("on", rig.ci().site.id); rig.type("36.3"); rig.tab(); },
        1500,
        function () { rig.clickItem(rig.byName("checkin-stop")); },
        2500,
        function () { rig.say("notice", panel.result ? panel.result.text : ""); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TabKeepsTest(unittest.TestCase):
    def test_tab_after_typing_keeps_each_reading(self):
        m = journey(sample(), "checkin", TYPED_THEN_TAB)
        self.assertEqual(m["on"], "waist")
        self.assertIn("saved_weight", m)
        self.assertIn("saved_waist", m)
        self.assertEqual(m["saved_count"], "2")


# round 33, M19: the window closes, the save fails (a lock stands in for a full disk), and the window opens again: what
# was entered was kept, and is saved then, never overwritten by the empty check-in left behind
FAILED_ON_CLOSE = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); },
        1200,
        function () { rig.type("36.3"); rig.enter(); },
        1200,
        function () { rig.run(["bash", "-c", "rm -f \\"$1/.lock\\"; mkdir \\"$1/.lock\\"", "x", rig.data()]); },
        500,
        function () { rig.hide(); },
        2500,
        function () { rig.run(["rmdir", rig.data() + "/.lock"]); },
        500,
        function () { rig.show(); },
        2500,
        function () { rig.say("notice", panel.notice); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FailedOnCloseTest(unittest.TestCase):
    def test_what_was_entered_is_saved_when_the_window_opens(self):
        m = journey(sample(), "checkin", FAILED_ON_CLOSE)
        self.assertEqual(m["saved_count"], "2")
        self.assertEqual(m["notice"], "Your check-in so far is saved.")


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TypedSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample()

    def test_a_complete_typed_reading_is_saved(self):
        m = journey(self.data, "checkin", WEIGHT_THEN_TYPED_WAIST % "36.3")
        self.assertEqual(m["on"], "waist")
        self.assertEqual(m["saved_count"], "2")
        self.assertIn("saved_waist", m)
        self.assertEqual(m["notice"], "Your check-in is saved.")

    def test_one_that_doesnt_pass_waits_and_is_named(self):
        # round 42, B1: saved by the window, the reading was named and dropped; it waits for Start check-in now
        steps = (WEIGHT_THEN_TYPED_WAIST % "3") + 'function () { rig.say("header", panel.notice); },'
        m = journey(self.data, "checkin", steps)
        self.assertEqual(m["saved_count"], "1")
        self.assertNotIn("saved_waist", m)
        notice = m["header"].replace("\u00a0", " ")
        self.assertTrue(notice.startswith("Your check-in so far is saved. Waist waits for you. Outside "), notice)
        self.assertTrue(notice.endswith(" Start check-in to confirm or fix it."), notice)


# round 33, G-11: Enter on an empty box said nothing and stayed; it says the way on
EMPTY_ENTER = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.enter(); },
        800,
        function () { rig.say("on", rig.ci().site.id); rig.say("message", rig.ci().message); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EmptyEnterTest(unittest.TestCase):
    def test_enter_on_an_empty_box_says_the_way_on(self):
        m = journey(sample(), "checkin", EMPTY_ENTER)
        self.assertEqual(m["on"], "weight")
        self.assertEqual(m["message"], "Type a reading, or press Tab to skip it.")


if __name__ == "__main__":
    unittest.main()
