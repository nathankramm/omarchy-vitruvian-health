"""Round 37, R27-F10: the window asked for 760 px of height whatever the screen, so on a 1280 × 720 screen under
Omarchy's 26 px bar it ran past the bottom. It now asks for no more than Hyprland leaves free on its monitor (the
monitor's height in logical px less what its bars reserve); where nothing says (offscreen, another compositor) it asks
760 as before, so every bench keeps the size it sets. Offscreen, with Hyprland's monitor report given by the rig."""

import json
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

CASES = {
    # 1920 × 1080 at 150%: 720 logical, 26 reserved by the bar
    "small": {"width": 1920, "height": 1080, "scale": 1.5, "reserved": [0, 26, 0, 0], "transform": 0},
    # the owner's 1920 × 1200 at 150%: 774 free
    "roomy": {"width": 1920, "height": 1200, "scale": 1.5, "reserved": [0, 26, 0, 0], "transform": 0},
    # a 1280 × 720 mode turned a quarter: 1280 tall, its bar at the bottom
    "turned": {"width": 1280, "height": 720, "scale": 1, "reserved": [0, 0, 0, 26], "transform": 1},
    "nothing": None,
}
STEPS = "".join(
    f"""
        function () {{ panel.monitorInfo = {json.dumps(info)}; }}, 300,
        function () {{ rig.say("{name}", rig.win.implicitHeight); }},
"""
    for name, info in CASES.items()
)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FitsTest(unittest.TestCase):
    def test_the_window_asks_for_no_more_than_the_free_height(self):
        m = journey(sample(), "body", '{ wait: "Body" },' + STEPS)
        self.assertEqual(m["small"], "694")
        self.assertEqual(m["roomy"], "760")
        self.assertEqual(m["turned"], "760")
        self.assertEqual(m["nothing"], "760")
        self.assertNotIn("qml_error", m)

    def test_offscreen_nothing_says_so_the_bench_size_holds(self):
        m = journey(sample(), "body", '{ wait: "Body" }, function () { rig.say("h", rig.win.implicitHeight); },')
        self.assertEqual(m["h"], "760")


if __name__ == "__main__":
    unittest.main()
