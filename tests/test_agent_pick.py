"""Onboarding sees the agent you pick (round 25, review #22): Omarchy's list writes defaults/agent from its own
window, so after Choose an agent the window asks for the card again every 2 s for 2 minutes. Before, onboarding still
said "No default agent is set yet" 6 s after the pick, with Test it hidden."""

import os
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

NONE_YET = "No default agent is set yet. Choose an agent opens Omarchy's list to pick one."
YOURS = "Yours is Claude, your Omarchy default. Vitruvian checks everything it writes."


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PickTest(unittest.TestCase):
    def test_the_pick_shows_within_seconds(self):
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        steps = f"""
        2000,
        function () {{ panel.onboardingStep = "agent"; }}, 1500,
        function () {{
            rig.say("before", rig.byText("{NONE_YET}") !== null);
            rig.click("Choose an agent", true);
        }}, 800,
        function () {{ rig.run(["bash", "-c", "echo claude > {agent}"]); }}, 6000,
        function () {{
            rig.say("yours", rig.byText("{YOURS}") !== null);
            var test = rig.byText("Test it");
            rig.say("test_it", test !== null && test.visible);
        }},
"""
        m = journey(sample(), "onboarding", steps, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertEqual(m["before"], "true", m)
        # the menu itself, which --pick opened only while no default was set (round 30, M23)
        self.assertIn("omarchy-shell omarchy.agents open", " ".join(m["opened"]))
        self.assertEqual((m["yours"], m["test_it"]), ("true", "true"), m)


if __name__ == "__main__":
    unittest.main()
