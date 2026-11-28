"""Round 35, G-4 (= R30-G-9): closing the window at "Your first check-in" skipped the agent and health-data steps for
good: the window opened on Body, nothing led back, and Test it and the one explanation of an agent were on the skipped
step. Body now says "Setup isn't finished" with a link back until the last step is reached. A record from before the
line (an agent tested, or anything added beyond the setup and check-ins) never sees it. Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, TO_FIRST_CHECKIN, journey
from vitruvian import extras


def set_up_home():
    home = helpers.new_home()
    helpers.run(home, "details-save", json.dumps({"birth_year": "1985", "height": {"text": "5 10"}}))
    return home


def resume(home):
    return helpers.run(home, "card")[0]["onboarding"]["resume"]


class EngineTest(unittest.TestCase):
    def test_left_at_the_check_in_it_offers_the_rest(self):
        self.assertEqual(resume(set_up_home()), extras.FINISH_SETUP)

    def test_the_last_step_ends_it(self):
        home = set_up_home()
        out, code = helpers.run(home, "setup-finished")
        self.assertEqual(code, 0, out)
        self.assertIsNone(resume(home))

    def test_a_record_that_went_on_never_sees_it(self):
        home = set_up_home()
        helpers.write_index(home, [helpers.entry("ldl_c", 104, "2026-10-20", source="document")])
        self.assertIsNone(resume(home))
        home = set_up_home()
        with open(os.path.join(home, "agent-test.json"), "w", encoding="utf-8") as f:
            json.dump({"ok": True}, f)
        self.assertIsNone(resume(home))

    def test_not_before_the_height_and_year(self):
        self.assertIsNone(resume(helpers.new_home()))


STEPS = """
        function () { rig.closeWindow(); }, 1500,
        function () { rig.show(); }, 2500,
        function () {
            rig.say("first_view", panel.view);
            rig.say("offered", rig.shownChain(rig.byName("finish-setup")));
            rig.click("Finish setup ›", true);
        },
        { wait: "Your first check-in" },
        function () { rig.click("Skip for now", true); },
        { wait: "Your agent" },
        function () { rig.say("agent_step", true); rig.click("Next", true); },
        { wait: "Health data" },
        function () { rig.click("Skip for now", true); }, 2000,
        function () { rig.say("end", panel.view); rig.say("resume", panel.card.onboarding.resume === null); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_closed_at_the_first_check_in_it_comes_back(self):
        m = journey("-", "", TO_FIRST_CHECKIN + STEPS)
        self.assertEqual((m.get("first_view"), m.get("offered")), ("body", "true"), m)
        self.assertEqual(m.get("agent_step"), "true", m)
        self.assertEqual((m.get("end"), m.get("resume")), ("body", "true"), m)


if __name__ == "__main__":
    unittest.main()
