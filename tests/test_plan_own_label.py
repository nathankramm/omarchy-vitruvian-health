"""The Plan tab labels Vitruvian's own lines as the plan PDF does (round 46b, the README's plan.png): the Checked line
and the read-it-yourself line sat unlabeled at the top right, where the PDF heads the same lines "From Vitruvian". The
tab now heads them with the PDF's own words, over the lines where they were; beside a setup taller than they are, as on
the README's sample, the tab is no taller. Every record is synthetic."""

import os
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian import plan_export

README_TOOL = os.path.join(helpers.REPO, "tools", "readme_fixture.py")


def readme_sample():
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "readme")
    # dated today, as the window reads it
    env = {k: v for k, v in os.environ.items() if k not in ("VITRUVIAN_TODAY", "VITRUVIAN_NOW")}
    subprocess.run([sys.executable, "-B", README_TOOL, out], check=True, capture_output=True, env=env)
    return out


class SameWordsTest(unittest.TestCase):
    def test_the_tab_heads_both_blocks_with_the_pdfs_words(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            tab = f.read()
        self.assertIn(f'objectName: "plan-own-label"\n                    text: "{plan_export.OWN_TITLE}"', tab)
        self.assertIn(f'text: "{plan_export.AGENT_TITLE}"', tab)


MEASURE = """
        function () { panel.go("plan"); }, 2500,
        function () {
            var header = rig.byName("plan-vitruvian"), own = rig.byName("plan-own-lines");
            var label = rig.byName("plan-own-label"), first = rig.byName("plan-checked");
            var top = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0).y; };
            rig.say("own_shown", own !== null && own.shown);
            rig.say("label_shown", label !== null && rig.shownChain(label));
            rig.say("label", label !== null ? rig.plainOf(label.text) : "");
            rig.say("caps", label !== null && label.font.capitalization === Font.AllUppercase);
            if (label === null || first === null || !rig.shownChain(first)) return;
            var same_x = Math.abs(rig.xOf(label) - rig.xOf(first)) < 1;
            rig.say("label_over_lines", top(label) + label.height <= top(first) && same_x);
            rig.say("side", header.side);
            rig.say("header", Math.round(header.height));
            rig.say("setup", Math.round(header.children[0].implicitHeight));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LabelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = journey(readme_sample(), "plan", MEASURE, width=1280, height=774)
        cls.wide = journey(sample(), "plan", MEASURE, width=1280, height=774)
        cls.narrow = journey(sample(), "plan", MEASURE, width=760, height=760)

    def test_vitruvians_lines_are_headed_from_vitruvian(self):
        for m in (self.readme, self.wide, self.narrow):
            with self.subTest(side=m.get("side")):
                self.assertEqual(m.get("own_shown"), "true")
                shown = (m.get("label_shown"), m.get("label"), m.get("caps"))
                self.assertEqual(shown, ("true", "From Vitruvian", "true"))
                self.assertEqual(m.get("label_over_lines"), "true")

    def test_beside_a_taller_setup_the_tab_is_no_taller(self):
        self.assertEqual(self.readme.get("side"), "true")
        self.assertEqual(self.readme.get("header"), self.readme.get("setup"))


if __name__ == "__main__":
    unittest.main()
