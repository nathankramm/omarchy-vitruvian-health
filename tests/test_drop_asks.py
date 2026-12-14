"""Round 35, M12 (E-2): a file dropped anywhere on the window went to the agent at once: a mistaken drop on any tab
started the agent with no question, and what leaves the computer can't be taken back. A drop asks first now, on the Add
view, in Add's own words ("Send to your agent"); Cancel, or leaving the view, sends nothing. Offscreen, on the sample,
with real clicks. Every file is synthetic."""

import os
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
        function () { panel.go("health"); }, 1500,
        function () { panel.dropped(["%s"]); },
        { wait: "Send to your agent" },
        function () {
            rig.say("asked_view", panel.view);
            rig.say("asked_waiting", panel.card.waiting.add);
            rig.say("asked", rig.byName("drop-ask") !== null);
        },
        function () { rig.clickItem(rig.byName("drop-%s")); },
        2500,
        function () { rig.say("after_view", panel.view); rig.say("after_waiting", panel.card.waiting.add); },
"""


def a_pdf():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab report.pdf")
    with open(path, "wb") as f:
        f.write(b"%PDF-1.4\n% a synthetic lab report\n")
    return path


@unittest.skipUnless(HAS_SHELL, NEEDS)
class DropAsksTest(unittest.TestCase):
    def test_a_drop_asks_and_sends_only_on_send(self):
        m = journey(sample(), "", STEPS % (a_pdf(), "ask-go"))
        self.assertEqual((m["asked_view"], m["asked_waiting"], m["asked"]), ("add", "false", "true"))
        self.assertEqual(m["after_waiting"], "true")

    def test_cancel_sends_nothing(self):
        m = journey(sample(), "", STEPS % (a_pdf(), "ask-cancel"))
        self.assertEqual(m["asked_waiting"], "false")
        self.assertEqual(m["after_waiting"], "false")


if __name__ == "__main__":
    unittest.main()
