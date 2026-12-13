"""Round 27, F12: the bar menu's Make a plan, refused, opened the Plan tab and dropped the refusal: nothing said why.
Since round 69 the bar opens the window with Make a plan's own question, so a refusal is the window's own, beside Make
a plan, with the way on when no agent is set. Offscreen, on the sample; the payload is the bar's own."""

import json
import os
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

PAYLOAD = json.dumps({"view": "plan", "units": "us", "confirm": "coach"})
STEPS = f"""
        function () {{ panel.open({json.dumps(PAYLOAD)}); }}, 2500,
        function () {{
            rig.say("view", panel.view);
            rig.say("said", rig.texts().indexOf("No default agent is set.") >= 0);
            rig.say("link", rig.texts().indexOf("Choose an agent") >= 0);
            rig.say("coach", rig.verbs("coach"));
        }},
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class MenuRefusalTest(unittest.TestCase):
    def test_the_window_says_why(self):
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        m = journey(sample(), "", STEPS, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertEqual((m.get("view"), m.get("said"), m.get("link")), ("plan", "true", "true"), m)
        self.assertEqual(m.get("coach"), "0", m)


if __name__ == "__main__":
    unittest.main()
