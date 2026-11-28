"""Round 27, F12: the bar menu's Make a plan, refused, opened the Plan tab and dropped the refusal: nothing said why.
The bar now hands the refusal to the window, which says it beside Make a plan, with the way on when no agent is set.
Offscreen, on the sample; the payload is the bar's own."""

import json
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

PAYLOAD = json.dumps({"view": "plan", "units": "us", "notice": "No agent is set. Choose one first.", "pick": True})
STEPS = f"""
        function () {{ panel.open({json.dumps(PAYLOAD)}); }}, 2500,
        function () {{
            rig.say("view", panel.view);
            rig.say("said", rig.texts().indexOf("No agent is set. Choose one first.") >= 0);
            rig.say("link", rig.texts().indexOf("Choose an agent") >= 0);
        }},
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class MenuRefusalTest(unittest.TestCase):
    def test_the_window_says_why(self):
        m = journey(sample(), "", STEPS)
        self.assertEqual((m.get("view"), m.get("said"), m.get("link")), ("plan", "true", "true"), m)


if __name__ == "__main__":
    unittest.main()
