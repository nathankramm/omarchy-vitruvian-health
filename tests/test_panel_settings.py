"""Round 37, R24-F8: a window summoned without the bar's payload (Omarchy's menu, a key binding) kept its defaults, so
Units and Data folder set in the bar widget's settings were ignored there. The shell hands every plugin its bar layout
(`barConfig`), where the widget's own entry keeps those settings; the window reads them when no payload says
otherwise, and a payload still wins. Offscreen, through the real window."""

import json
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

PLUGIN = "io.github.nathankramm.vitruvian"
LAYOUT = {
    "left": ["clock"],
    "right": [{"id": "battery"}, {"id": PLUGIN, "units": "metric", "dataPath": "/somewhere/else/vitruvian"}],
}
STEPS = """
        { wait: "Body" },
        function () {
            panel.shell = { barConfig: { layout: THE_LAYOUT }, hide: function (id) { return rig.fakeShell.hide(id); } };
            panel.open(OPENED);
        },
        2500,
        function () {
            rig.say("units", panel.units);
            rig.say("data", panel.dataPath);
            rig.say("card_units", panel.card ? panel.card.units : "");
        },
"""


def opened(payload):
    steps = STEPS.replace("THE_LAYOUT", json.dumps(LAYOUT)).replace("OPENED", json.dumps(json.dumps(payload)))
    return journey(sample(), "body", steps)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SettingsTest(unittest.TestCase):
    def test_no_payload_reads_the_widgets_own_settings(self):
        m = opened({})
        self.assertEqual((m["units"], m["data"], m["card_units"]), ("metric", "/somewhere/else/vitruvian", "metric"))

    def test_a_payload_still_wins(self):
        m = opened({"units": "us", "dataPath": ""})
        self.assertEqual((m["units"], m["data"], m["card_units"]), ("us", "", "us"))


if __name__ == "__main__":
    unittest.main()
