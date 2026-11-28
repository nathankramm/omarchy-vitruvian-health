"""Links read the Omarchy way: a pointing hand and the accent under the pointer, never an underline
(D180). Offscreen with a real pointer, as tools/records-bench.sh works."""

import glob
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_coach import text_of


def qml_files():
    return glob.glob(os.path.join(helpers.REPO, "qml", "**", "*.qml"), recursive=True)


class NoUnderlineTest(unittest.TestCase):
    def test_nothing_is_underlined(self):
        for path in qml_files():
            with open(path, encoding="utf-8") as f:
                self.assertNotIn("font.underline", f.read(), path)

    def test_no_text_keeps_the_markup_that_underlines(self):
        """StyledText underlines every <a>, and linkColor is all it offers."""
        for path in qml_files():
            with open(path, encoding="utf-8") as f:
                self.assertNotIn("Text.StyledText", f.read(), path)

    def test_the_height_says_no_underline(self):
        self.assertIn("text-decoration:none", text_of("qml", "views", "Body.qml"))

    def test_a_link_with_its_own_color_keeps_the_accent(self):
        """`color` is the hover's: a link that set it would lose the accent."""
        self.assertIn("restColor: link.loud", text_of("qml", "BarDropdown.qml"))
        # the accent, or the engine's link color where the theme's accent falls short (D204)
        self.assertIn(
            "root.lit ? (root.paint ? root.paint.link : Commons.Color.accent) : root.restColor",
            text_of("qml", "VLink.qml"),
        )


@unittest.skipUnless(shutil.which("quickshell"), "quickshell is not installed")
class PointerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "link-bench.sh")
        out = subprocess.run([bench, sample], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_the_height_takes_the_accent_under_the_pointer(self):
        self.assertEqual(self.m["hover_link"], "details")
        self.assertEqual(self.m["hover_tint"], self.m["accent"])
        self.assertEqual(self.m["hover_markup_accent"], "true")

    def test_at_rest_it_reads_as_the_line(self):
        self.assertEqual(self.m["link_at_rest"], "true")
        self.assertNotEqual(self.m["rest_tint"], self.m["accent"])

    def test_it_keeps_its_accessible_name(self):
        self.assertTrue(self.m["name"].startswith("The ideal at 6′2″:"))
        self.assertNotIn("<a", self.m["name"])

    def test_a_metric_name_does_the_same(self):
        self.assertEqual(self.m["vlink_hover"], self.m["accent"])
        self.assertEqual(self.m["vlink_underlined"], "false")


if __name__ == "__main__":
    unittest.main()
