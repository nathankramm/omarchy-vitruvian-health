"""D182: Save plan as PDF with a real click, offscreen through tools/plan-pdf-bench.sh: the link shows
under a plan that passed, the click saves the file and the toast names it, and with no plan there is
no link. The fake browser prints; tests/test_plan_pdf_print.py is the real one."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")


def bench(sample):
    tool = os.path.join(helpers.REPO, "tools", "plan-pdf-bench.sh")
    out = subprocess.run([tool, sample], check=True, capture_output=True, text=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/plan-pdf-bench.sh)",
)
class SavePlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        cls.m = bench(sample)
        shutil.rmtree(os.path.join(sample, "plans"))
        cls.none = bench(sample)

    def test_the_link_shows_under_a_plan_that_passed(self):
        self.assertEqual((self.m["link_visible"], self.m["link_text"]), ("true", "Save plan as PDF"))

    def test_it_can_be_reached(self):
        self.assertEqual(self.m["in_view"], "true")

    def test_a_click_saves_the_file_and_says_so_beside_the_button(self):
        # D187: a click opens the folder; round 18: "Saved · Open folder ›" on the button's own line
        self.assertEqual(self.m["result"], "Saved · Open folder ›")
        # round 76: beside the buttons where their line leaves it room, else on its own line under them
        fits = float(self.m["result_width"]) <= float(self.m["room"])
        self.assertEqual(self.m["result_place"], "beside" if fits else "below")
        if fits:
            self.assertEqual(self.m["result_mid"], self.m["button_mid"])
        else:
            self.assertGreaterEqual(int(self.m["result_top"]), int(self.m["actions_bottom"]))
        self.assertEqual(self.m["notice"], "")
        self.assertTrue(self.m["notice_file"].endswith("/exports"))
        self.assertEqual(self.m["file_saved"], "true")

    def test_no_plan_no_link(self):
        self.assertEqual(self.none["link_visible"], "false")

    @unittest.skipUnless(shutil.which("chromium") and shutil.which("pdftotext"), "needs Chromium and pdftotext")
    def test_a_real_print_keeps_its_lines(self):
        """D185: tools/plan_pdf_check.py on the bench's real print."""
        self.assertEqual(self.m["pages"], "1")
        self.assertEqual(
            (self.m["range_splits"], self.m["lone_words"], self.m.get("bad_breaks")),
            ("0", "0", "0"),
            self.m.get("broken"),
        )


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/wrap-bench.sh)",
)
class WrapBenchTest(unittest.TestCase):
    def test_at_760_px_no_number_leaves_its_unit_and_no_range_splits(self):
        """D183, D185, on the longest sample there is."""
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample, "--overflow"], check=True, capture_output=True)
        bench_tool = os.path.join(helpers.REPO, "tools", "wrap-bench.sh")
        out = subprocess.run([bench_tool, "plan", sample], check=True, capture_output=True, text=True).stdout
        got = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        self.assertEqual(got["split"], "0", out)
        # the bench read wrapped lines with numbers in them; since Food is two lines (D330) no wrapped line at 760 px
        # holds a range, so a range is counted only where one wraps
        self.assertGreater(int(got["pairs"]), 0, out)


if __name__ == "__main__":
    unittest.main()
