"""Round 38, M24: the window's fit was reckoned at Omarchy's default 12 px text, so at a text size of 16, in a 760 x 560
window (half a screen beside the agent's terminal), Body's "% of ideal" column and Review's Fix ran past the edge at
100%, and the zoom was never held below 100%. The fit is reckoned at the shell's own text size now, and the zoom is
held below 100% where 100% is cut, the line under the view saying so. Offscreen through tools/journey-bench.sh."""

import os
import subprocess
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, sample

BENCH = os.path.join(helpers.REPO, "tools", "journey-bench.sh")
STEPS = """
3000,
function () {
    var z = rig.byName("zoom-held");
    var p = rig.view();
    while (p && p.vitruvianZoom === undefined)
        p = p.parent;
    rig.say("zoom", p ? Math.round(100 * p.vitruvianZoom) : -1);
    rig.say("held", z !== null && z.visible ? z.text : "");
    rig.layout("body");
},
"""


def measured(text_size, width=760, height=560):
    work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(work, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(STEPS)
    env = dict(os.environ, TEXT_SIZE=str(text_size), JOURNEY_TIMEOUT="240")
    out = subprocess.run(
        [BENCH, sample(), "body", path, str(width), str(height)], capture_output=True, text=True, env=env
    )
    m = {"issues": []}
    for line in out.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            if k == "layout_issue":
                m["issues"].append(v)
            else:
                m[k] = v
    return m


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TextSizeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.default, cls.large = measured(12), measured(16)

    def test_at_the_default_size_nothing_is_held(self):
        self.assertEqual((self.default["zoom"], self.default["held"]), ("100", ""), self.default)

    def test_at_16_px_the_zoom_is_held_below_100_and_said(self):
        self.assertLess(int(self.large["zoom"]), 100, self.large)
        self.assertTrue(self.large["held"].startswith("Zoom held at "), self.large)

    def test_at_16_px_nothing_is_cut(self):
        self.assertEqual([i for i in self.large["issues"] if "edge" in i or "past" in i], [], self.large["issues"])


if __name__ == "__main__":
    unittest.main()
