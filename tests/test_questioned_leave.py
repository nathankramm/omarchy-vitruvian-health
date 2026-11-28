"""Round 40, H1 (R38-B-6's fix was incomplete): a reading the check-in questions ("Last reading was 199.8 lb on …
Press Enter to keep it.") joined `confirmed` the moment the question showed, so leaving by Esc, a tab or a close saved
150 lb as confirmed, under "Your check-in so far is saved." Only the second Enter on that reading confirms it now; every
way out keeps it waiting for Start check-in, named with why. Offscreen, on the sample, with real keys and clicks; the
journey bench mounts the panel in a Loader, as Omarchy's shell does."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

# 150 typed for a last weight of 199.8 lb: the change check questions it
QUESTIONED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("site", rig.ci().site.id); rig.type("150"); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.say("asked", rig.ci().message);
                      rig.say("confirmed_on_the_question", rig.ci().confirmedSites().join(",")); },
"""
REOPENED = """
        function () { rig.show(); },
        { until: function () { return panel !== null && panel.notice !== ""; }, tries: 40 },
        function () { rig.say("notice", panel.notice); rig.say("notice_good", panel.noticeGood); },
"""
TAB = 'function () { rig.click("Health", true); }, 2500, function () { rig.say("notice", panel.notice); },'
ESC = 'function () { rig.esc(); }, 2500, function () { rig.say("notice", panel.notice); },'
CLOSE = "function () { rig.hide(); }, 2500," + REOPENED
# the compositor closes it (Super W): the panel is unloaded with the window
UNLOADED = "function () { rig.closeWindow(); }, 2500," + REOPENED
SECOND_ENTER = "function () { rig.enter(); }, 1200, function () { rig.esc(); }, 2500,"
WAITS = "Weight waits for you. Last reading was 199.8 lb on "


@unittest.skipUnless(HAS_SHELL, NEEDS)
class QuestionedReadingWaitsTest(unittest.TestCase):
    def left(self, way):
        m = journey(sample(), "checkin", QUESTIONED + way)
        self.assertEqual(m["site"], "weight")
        self.assertIn("Press Enter to keep it.", m["asked"])
        self.assertEqual(m["confirmed_on_the_question"], "")
        return m

    def assert_waits(self, m):
        self.assertEqual(m["saved_count"], "0", m)
        self.assertNotIn("saved_weight", m)
        notice = m["notice"].replace("\u00a0", " ")
        self.assertTrue(notice.startswith("The check-in was not saved. " + WAITS), notice)
        self.assertTrue(notice.endswith(" Start check-in to confirm or fix it."), notice)

    def test_esc_keeps_it_waiting(self):
        self.assert_waits(self.left(ESC))

    def test_a_tab_keeps_it_waiting(self):
        self.assert_waits(self.left(TAB))

    def test_closing_keeps_it_waiting(self):
        m = self.left(CLOSE)
        self.assert_waits(m)
        self.assertEqual(m["notice_good"], "false")

    def test_the_panel_unloaded_keeps_it_waiting(self):
        self.assert_waits(self.left(UNLOADED))

    def test_the_second_enter_keeps_it(self):
        m = journey(sample(), "checkin", QUESTIONED + SECOND_ENTER)
        self.assertEqual(m["saved_count"], "1", m)
        self.assertAlmostEqual(float(m["saved_weight"]), 68.04, places=1)


if __name__ == "__main__":
    unittest.main()
