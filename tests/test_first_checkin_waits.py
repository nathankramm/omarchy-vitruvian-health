"""Round 51, a stranger's first install: a reading left waiting in the first check-in (out of range, then Esc) gave the
notice "Your check-in so far is saved. Waist waits for you. … Start check-in to confirm or fix it." on onboarding's
agent step, which shows no Start check-in: the button came back only after setup ended. Now onboarding returns to the
first check-in's own step, where Start check-in reopens that reading; with nothing waiting it goes on as before
(D187)."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_seamless import HAS_SHELL, NEEDS, TO_FIRST_CHECKIN, journey

START = 'rig.byName("onboarding-start-checkin")'
IN_CHECKIN = "{ until: function () { return rig.ci() !== null && rig.ci().site !== null; } },"


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WaitingReadingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        steps = f"""
        function () {{ rig.click("Start check-in", true); }},
        {IN_CHECKIN}
        function () {{ rig.type("199.8"); rig.enter(); }}, 800,
        function () {{ rig.type("88"); rig.key(Qt.Key_Right); rig.type("88.1"); }}, 600,
        function () {{ rig.esc(); }}, 1500,
        function () {{
            rig.say("view", panel.view);
            rig.say("notice", panel.notice);
            rig.say("start", {START} !== null);
            rig.say("heading", rig.byText("Your first check-in", true) !== null);
            rig.say("agent", rig.byText("Your agent", true) !== null);
            rig.click("Start check-in", true);
        }},
        {IN_CHECKIN}
        function () {{ rig.say("reopened", rig.ci().site.id); }},
        """
        cls.m = journey("-", "", TO_FIRST_CHECKIN + steps)

    def test_the_notice_names_start_check_in(self):
        self.assertIn("Waist waits for you", self.m["notice"])
        self.assertTrue(self.m["notice"].endswith("Start check-in to confirm or fix it."), self.m["notice"])

    def test_onboarding_shows_the_button_the_notice_names(self):
        self.assertEqual(self.m["view"], "onboarding")
        self.assertEqual((self.m["start"], self.m["heading"], self.m["agent"]), ("true", "true", "false"), self.m)

    def test_start_check_in_reopens_the_waiting_reading(self):
        self.assertEqual(self.m["reopened"], "waist")
        self.assertEqual(self.m["saved_weight"], str(round(199.8 * 0.45359237, 4)))
        self.assertNotIn("saved_waist", self.m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NothingWaitingTest(unittest.TestCase):
    def test_a_check_in_with_nothing_waiting_goes_on_to_the_agent(self):
        steps = f"""
        function () {{ rig.click("Start check-in", true); }},
        {IN_CHECKIN}
        function () {{ rig.type("199.8"); rig.enter(); }}, 800,
        function () {{ rig.esc(); }}, 1500,
        {{ wait: "Your agent" }},
        function () {{ rig.say("start", {START} !== null); }},
        """
        m = journey("-", "", TO_FIRST_CHECKIN + steps)
        self.assertEqual(m["start"], "false")


if __name__ == "__main__":
    unittest.main()
