"""Add's "In <folder>" line (round 28; found in round 25): a downloads folder with a long path never runs past the
window's edge, and never breaks inside a name (round 46b): it stays on one line, elided in its middle. Offscreen,
through tools/journey-bench.sh, at 760 px."""

import os
import tempfile
import unittest

import helpers
import scenarios
from test_seamless import HAS_SHELL, NEEDS, journey

MEASURE = """
        1500,
        function () {
            var t = rig.byName("add-list-title");
            rig.say("found", t !== null);
            rig.say("lines", t ? t.lineCount : 0);
            rig.say("elided", t !== null && t.truncated && t.elide === Text.ElideMiddle);
            rig.say("right", t ? Math.round(t.mapToItem(rig.win.contentItem, t.contentWidth, 0).x) : 0);
            rig.say("edge", Math.round(rig.win.contentItem.width));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class FolderWrapsTest(unittest.TestCase):
    def test_a_long_path_stays_whole_inside_the_window(self):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        long_dir = os.path.join(root, *(["a-folder-with-a-rather-long-name-for-its-downloads"] * 4))
        os.makedirs(long_dir)
        # the list, and its folder's line, show only where a health file is (round 78)
        with open(os.path.join(long_dir, "lab-results.jpg"), "w", encoding="utf-8") as f:
            f.write("a made-up photo")
        # not the sample: a sample lists only its own downloads
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        m = journey(home, "add", MEASURE, width=760, env={"VITRUVIAN_DOWNLOADS": long_dir})
        self.assertEqual(m["found"], "true")
        self.assertEqual((m["lines"], m["elided"]), ("1", "true"))
        self.assertLessEqual(int(m["right"]), int(m["edge"]))


if __name__ == "__main__":
    unittest.main()
