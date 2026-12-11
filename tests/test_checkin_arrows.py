"""Check-in arrows (round 25, the owner's first day of real use): Up and Down move exactly one site each way, Down
checking what was typed; Enter and Next go to the next site that still needs a reading. Every button has its own key,
so F6 is gone from the check-in and its hint (narrows D175)."""

import os
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample

# as the QML writes it, each no-break space as its escape
HINT = "\\u00a0".join(
    ["↑", "↓", "=", "move", "· Enter", "=", "next", "· ←", "→", "=", "readings", "· Tab", "=", "skip", "· Esc", "="]
)
# and the last key's action whole: at 760 px "save what's" ended a line and "done and stop" started the next (round 64)
HINT += "\\u00a0save\\u00a0what's\\u00a0done\\u00a0and\\u00a0stop"

MOVES = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.key(Qt.Key_Down); },
        900,
        function () { rig.say("after_down", rig.ci().site.id); rig.key(Qt.Key_Down); },
        600,
        function () {
            rig.say("empty_down", rig.ci().site.id);
            rig.say("waist_skipped", rig.ci().skipped.waist === true);
            rig.key(Qt.Key_Up);
        },
        600,
        function () { rig.say("up_once", rig.ci().site.id); rig.key(Qt.Key_Up); },
        600,
        function () {
            rig.say("up_twice", rig.ci().site.id);
            rig.say("weight_back", rig.ci().fields[0].text);
            rig.enter();
        },
        900,
        function () { rig.say("enter_to", rig.ci().site.id); rig.esc(); },
        2500,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ArrowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = journey(sample(), "checkin", MOVES)

    def test_down_moves_one_site_and_keeps_the_reading(self):
        self.assertEqual(self.m["after_down"], "waist")
        self.assertIn("saved_weight", self.m)

    def test_down_on_an_empty_site_moves_one_and_skips_nothing(self):
        self.assertEqual(self.m["empty_down"], "neck")
        self.assertEqual(self.m["waist_skipped"], "false")

    def test_up_moves_one_site_each_press(self):
        self.assertEqual((self.m["up_once"], self.m["up_twice"]), ("waist", "weight"))
        self.assertEqual(self.m["weight_back"], "199.8")

    def test_enter_goes_to_the_next_site_needing_a_reading(self):
        self.assertEqual(self.m["enter_to"], "waist")


class NoF6Test(unittest.TestCase):
    def test_the_hint_and_the_keys(self):
        def text(*parts):
            with open(os.path.join(helpers.REPO, "qml", *parts), encoding="utf-8") as f:
                return f.read()

        checkin = text("views", "CheckIn.qml")
        self.assertIn(HINT, checkin)
        for source in (checkin, text("VField.qml"), text("VButton.qml")):
            self.assertNotIn("Key_F6", source)
            self.assertNotIn("toButtons", source)


if __name__ == "__main__":
    unittest.main()
