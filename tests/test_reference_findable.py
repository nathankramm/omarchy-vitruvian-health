"""D149: Definitions is findable: one line per metric, and a metric's name opens its entry.

Offscreen, through tools/reference-bench.sh, on the overflow sample (every lab, the longest view)."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/reference-bench.sh)",
)
class ReferenceFindableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample, "--overflow"], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "reference-bench.sh")
        out = subprocess.run([bench, sample], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_collapsed_it_fits_in_about_two_window_heights(self):
        # one line more since round 36: the Plan tab's "Don't have this" is said once here, as it shows only on hover;
        # and since round 39 the one term that says exactly what "Checked by Vitruvian" covers (D375), which since round
        # 40 also says which lines are Vitruvian's (H2); and since round 65 Rewrite plan, each size that asks for one
        # with its reason and sources, as the owner asked (D511): about six lines more; and since round 70 Training
        # days, what Ask your agent may change in Your setup, as the owner asked (D542): three lines more, 70 px at 760
        self.assertLessEqual(float(self.m["collapsed_h"]), 2.55 * float(self.m["window_h"]))

    def test_the_footer_opens_every_entry_as_one_line(self):
        self.assertEqual(self.m["open_from_footer"], "none")

    def test_the_footer_opens_at_the_top(self):
        """D152 (D151 reverted): the footer link opens the reference at the top from every tab."""
        self.assertEqual(self.m["footer_y"], "0")
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            self.assertNotIn("referenceSection", f.read())

    def test_one_column_at_the_default_width(self):
        self.assertEqual(self.m["width"], "1100")
        self.assertEqual(self.m["columns"], "1")

    def test_the_waist_name_in_body_opens_the_waist_entry_in_view(self):
        self.assertEqual(self.m["after_click_view"], "reference")
        self.assertEqual(self.m["open_id"], "waist")
        self.assertEqual(self.m["entry_in_view"], "true")

    def test_back_returns_to_body(self):
        self.assertEqual(self.m["back_view"], "body")
        self.assertEqual(self.m["back_y"], self.m["body_y"])

    def test_a_lab_name_in_health_opens_its_entry_and_back_returns_to_the_same_place(self):
        self.assertEqual(self.m["health_open_id"], self.m["health_clicked"])
        self.assertEqual(self.m["health_back_view"], "health")
        # the bench scrolls Health 60 px: past its last line by the end padding (D173), it can
        self.assertEqual(self.m["health_y"], "60")
        self.assertEqual(self.m["health_back_y"], self.m["health_y"])


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/reference-bench.sh)",
)
class OneColumnTest(unittest.TestCase):
    """D152: the reference stays one column at every window width, the narrowest and a very wide one."""

    def columns_at(self, width):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample, "--overflow"], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "reference-bench.sh")
        out = subprocess.run([bench, sample, str(width)], check=True, capture_output=True, text=True).stdout
        return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_narrowest_and_wide(self):
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            narrowest = int(re.search(r"minimumSize: Qt.size\((\d+),", f.read()).group(1))
        for width in (narrowest, 2400):
            m = self.columns_at(width)
            self.assertEqual(m["width"], str(width))
            self.assertEqual(m["columns"], "1", width)


if __name__ == "__main__":
    unittest.main()
