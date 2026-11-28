"""Round 35, G-7, through the real window with real keys: at "Your first check-in" the birth-year box, hidden, kept the
keyboard: Enter saved the year again, and typing 2015 put "Vitruvian is for ages 16 and up." under the check-in step."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_seamless import HAS_SHELL, NEEDS, TO_FIRST_CHECKIN, journey

FOCUS = 'rig.byName("onboarding-start-checkin").activeFocus'


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FirstCheckInKeysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        steps = f"""
        500,
        function () {{ rig.say("focus", {FOCUS}); rig.type("2015"); }}, 600,
        function () {{ rig.say("age", rig.texts().indexOf("16 and up") >= 0); rig.enter(); }},
        {{ until: function () {{ return rig.ci() !== null && rig.ci().site !== null; }} }},
        function () {{ rig.say("after_enter", panel.view); }},
        """
        cls.m = journey("-", "", TO_FIRST_CHECKIN + steps)

    def test_the_step_has_the_keyboard(self):
        self.assertEqual(self.m["focus"], "true")

    def test_typing_edits_no_hidden_box(self):
        self.assertEqual(self.m["age"], "false")

    def test_enter_starts_the_check_in(self):
        self.assertEqual(self.m["after_enter"], "checkin")


if __name__ == "__main__":
    unittest.main()
