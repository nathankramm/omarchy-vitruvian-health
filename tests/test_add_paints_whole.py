"""Add a document shows whole on its first frame (round 79, item 111): the reading choice, the line on what the agent
sees and the send button's words are there when the page first paints, never filled in after, so nothing below them
moves. Add from another page twice, as its link does: first on a window that hasn't shown it yet, then again; each
measured on the first frame that paints it against the page once nothing runs. Every file is synthetic."""

import unittest

from test_lab_range_data import person
from test_local_reader import Models
from test_seamless import HAS_SHELL, NEEDS, journey

# Add's column on a frame: its height, each part's place and words, and whether the reading choice shows
SNAP = """
        function () {
            rig.memo.snap = function () {
                var drop = rig.byName("add-drop");
                if (drop === null || panel.view !== "add") return null;
                var privacy = rig.byName("add-privacy"), send = rig.byName("add-send"), readers = rig.byName("readers");
                var typed = rig.byText("Or type it", true);
                return JSON.stringify({
                    "height": drop.parent.implicitHeight,
                    "privacy": privacy ? [privacy.visible, privacy.text, privacy.y] : null,
                    "readers": readers ? [readers.visible, readers.y] : null,
                    "send": send ? send.text : null,
                    "typed": typed ? typed.mapToItem(drop.parent, 0, 0).y : null
                });
            };
            // the window Quickshell draws into, reached through an item in it: its frames as they are shown
            var frames = Qt.createQmlObject("import QtQuick\nItem { id: h; signal frame(); "
                + "Connections { target: h.Window.window; function onFrameSwapped() { h.frame(); } } }",
                rig.win.contentItem, "frames");
            frames.frame.connect(function () {
                if (rig.memo.first === null) rig.memo.first = rig.memo.snap();
            });
        },
"""


def opened(tag):
    return """
        function () { rig.memo.first = null; panel.go("add"); },
        { until: rig.settled, quiet: 3 },
        function () { rig.say("%s_first", rig.memo.first); rig.say("%s_settled", rig.memo.snap()); },
        function () { panel.go("body"); },
        { until: rig.settled, quiet: 3 },
""".replace("%s", tag)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class PaintsWholeTest(unittest.TestCase):
    def setUp(self):
        models = Models(self)
        models.free(30)
        self.m = journey(person(), "body", SNAP + opened("cold") + opened("warm"), env=models.env())
        self.assertNotIn("miss", self.m)

    def test_add_paints_whole_the_first_time_and_after(self):
        for tag in ("cold", "warm"):
            settled = self.m[f"{tag}_settled"]
            # the page settled with every part the engine gives it: the reading choice and the line on what's sent
            self.assertIn('"readers":[true', settled)
            self.assertNotIn('"privacy":[false', settled)
            self.assertEqual(self.m[f"{tag}_first"], settled, tag)


if __name__ == "__main__":
    unittest.main()
