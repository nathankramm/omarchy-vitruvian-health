"""D136: every window view scrolls when its content is taller than the window.
D148: every view scrolls through the one VScroll, a notch and a swipe moving as far as Omarchy's."""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import plan_layouts  # noqa: E402

QML = os.path.join(helpers.REPO, "qml")
# Your setup lives inside the Plan tab's scroller, so it scrolls with it
INSIDE = {"SetupForm.qml": "Plan.qml"}
# what only VScroll decides (D148): a view that sets one of these scrolls differently
SCROLL_OWN = ("WheelHandler", "boundsBehavior", "flickDeceleration", "maximumFlickVelocity", "Flickable {")
SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
# a frame's own work at this machine's full speed: inside one frame at 60 Hz
FRAME_MS = 16


def frame_limit(m):
    """FRAME_MS at this machine's full speed, longer as the UI thread runs slower now: the measure and the speed are
    D460's (plan_layouts.WORK_MS), never under FRAME_MS."""
    return FRAME_MS * max(1.0, float(m["work_ms"]) / plan_layouts.WORK_MS)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def views():
    return sorted(glob.glob(os.path.join(QML, "views", "*.qml")))


class ScrollTest(unittest.TestCase):
    def test_every_view_scrolls_through_vscroll(self):
        for path in views():
            name = os.path.basename(path)
            text = read(path)
            root = re.search(r"^([A-Z][A-Za-z]*) \{", text, re.M).group(1)
            for own in SCROLL_OWN:
                self.assertNotIn(own, text, name)
            if name in INSIDE:
                host = read(os.path.join(os.path.dirname(path), INSIDE[name]))
                self.assertIn("\nVScroll {", host, name)
                self.assertIn(name[:-4] + " {", host)
                continue
            self.assertEqual(root, "VScroll", name)
            self.assertIn("contentHeight:", text, name)

    def test_the_last_line_clears_the_footer(self):
        """D173: every scrolling view ends with room under its last line, so scrolled to the end it
        clears "Definitions ›"; only VScroll sets it."""
        text = read(os.path.join(QML, "VScroll.qml"))
        # zoomed with the window (round 32)
        self.assertIn("readonly property real endPadding: Zoom.px(parent, Style.space(48))", text)
        # content that fits never scrolls just for the room under it (round 26)
        self.assertIn(
            "bottomMargin: root.contentHeight <= root.height ? "
            "Math.min(root.endPadding, root.height - root.contentHeight) : root.endPadding",
            text,
        )
        self.assertIn("root.contentHeight + root.bottomMargin - root.height", text)
        for path in views():
            self.assertNotIn("bottomMargin", read(path), path)

    def test_vscroll_owns_the_wheel(self):
        text = read(os.path.join(QML, "VScroll.qml"))
        self.assertTrue(re.search(r"^Flickable \{", text, re.M))
        self.assertIn("clip: true", text)
        self.assertIn("boundsBehavior: Flickable.StopAtBounds", text)
        self.assertIn("readonly property real notchStep: Zoom.px(parent, Style.space(150))", text)
        self.assertIn("readonly property real swipeGain: 2.5", text)
        # the handler is the Flickable's direct child (4-space indent), or Qt's own wheel runs first
        self.assertIn("\n    WheelHandler {", text)
        for path in glob.glob(os.path.join(QML, "*.qml")) + views():
            if not path.endswith("VScroll.qml"):
                self.assertNotIn("Flickable {", read(path), path)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/scroll-bench.sh)",
)
class ScrollDistanceTest(unittest.TestCase):
    """The overflow review, offscreen, with real wheel events (tools/scroll-bench.sh). Every view is
    one VScroll; D163's 17-lab dictionary left Definitions too short for five notches."""

    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample, "--overflow"], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "scroll-bench.sh")
        out = subprocess.run([bench, "records", sample], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def number(self, key):
        return float(self.m[key])

    def test_a_notch_moves_one_notch_step(self):
        self.assertEqual(self.number("notch_step"), 150)
        self.assertEqual(self.number("notch_px"), self.number("notch_step"))

    def test_quick_notches_add_up(self):
        self.assertEqual(self.number("spin5_px"), 5 * self.number("notch_step"))

    def test_a_swipe_moves_its_pixels_times_the_gain(self):
        self.assertEqual(self.number("swipe40_px"), 40 * self.number("swipe_gain"))

    def test_a_notch_up_at_the_top_stays_put(self):
        self.assertEqual(self.number("top_px"), 0)

    def test_frames_stay_inside_a_60_hz_frame(self):
        """Each frame's own work, the CPU time the UI thread ran between two frames, fits a 60 Hz frame. Qt's frame
        time on the clock (frame_ms_max) read 18 ms on a busy machine, where the thread waited for a CPU (round 57,
        R54-5); it is printed, never held."""
        self.assertGreaterEqual(self.number("frames"), 100)
        self.assertLess(self.number("frame_cpu_ms_max"), frame_limit(self.m), self.m)

    def test_the_speed_is_measured_with_d460s_work(self):
        """WORK_MS holds only for the same fixed piece of work the freeze guard times."""
        with open(os.path.join(helpers.REPO, "tools", "scroll-bench.sh"), encoding="utf-8") as f:
            bench = f.read()
        loop = "for (var i = 0; i < 200000; i++) x = (x + i * 7) % 1000003;"
        self.assertIn(loop, bench)
        self.assertIn(loop, plan_layouts.HELD)


if __name__ == "__main__":
    unittest.main()
