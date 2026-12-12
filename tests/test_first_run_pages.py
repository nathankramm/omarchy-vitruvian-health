"""D520: before setup, a page only a tab opens (Body, Health, Plan, Records) is never painted half-made by a
page call (the bar's IPC, the live kit): the window opens setup, as its tabs, hidden until then, would."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey

SAID = """
        { until: function () { return panel.view !== ""; } }, 1500,
        function () { rig.say("view", panel.view); rig.say("onboarding", panel.onboarding); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class APageCallBeforeSetupTest(unittest.TestCase):
    def test_body_opens_setup(self):
        m = journey("-", "body", SAID)
        self.assertEqual((m["view"], m["onboarding"]), ("onboarding", "true"))

    def test_records_opens_setup(self):
        m = journey("-", "records", SAID)
        self.assertEqual((m["view"], m["onboarding"]), ("onboarding", "true"))

    def test_definitions_still_opens_itself(self):
        m = journey("-", "reference", SAID)
        self.assertEqual((m["view"], m["onboarding"]), ("reference", "false"))


if __name__ == "__main__":
    unittest.main()
