"""The reading column taller than the window scrolls on its own (D352; the owner, 2026-11-17: pinned in view while the
days scroll, "scrolls on its own only if it is taller than the window"). A one-day plan with about twice today's text in
a short window, offscreen with real wheel events: a notch over the reading column scrolls it and not the days; at its
end the wheel goes on to the page; a notch over the days scrolls the page and the reading column holds its place in
the window. A column that fits never scrolls on its own."""

import os
import subprocess
import sys
import tempfile
import unittest

from test_seamless import BENCH, HAS_SHELL, NEEDS, sample

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")

WHEEL = """
function () { panel.go("plan"); }, 3000,
function () {
    var v = rig.view(), r = rig.byName("plan-right");
    rig.memo.v = v; rig.memo.r = r;
    rig.memo.at = function () {
        return Math.round(r.mapToItem(rig.win.contentItem, 0, 0).y - v.mapToItem(rig.win.contentItem, 0, 0).y);
    };
    rig.say("two", v.twoColumns);
    rig.say("own", r !== null && r.contentHeight > r.height + 1);
    rig.say("page_max", Math.round(v.maxY));
    ev.mouseWheel(r, r.width / 2, 40, Qt.NoButton, Qt.NoModifier, 0, -120, -1);
},
800,
function () {
    var v = rig.memo.v, r = rig.memo.r;
    rig.say("over_column_inner", Math.round(r.contentY));
    rig.say("over_column_page", Math.round(v.contentY));
    for (var i = 0; i < 40; i++) ev.mouseWheel(r, r.width / 2, 40, Qt.NoButton, Qt.NoModifier, 0, -120, -1);
},
1500,
function () {
    var v = rig.memo.v, r = rig.memo.r;
    rig.say("column_end", Math.round(r.contentY) >= Math.round(r.maxY) - 1);
    rig.say("past_end_page", Math.round(v.contentY));
    v.contentY = 0; r.contentY = 0;
},
600,
function () {
    var v = rig.memo.v, r = rig.memo.r, day = rig.allNamed("plan-day")[0];
    rig.memo.before = rig.memo.at();
    ev.mouseWheel(day, 40, 20, Qt.NoButton, Qt.NoModifier, 0, -120, -1);
},
800,
function () {
    var v = rig.memo.v, r = rig.memo.r;
    rig.say("over_days_page", Math.round(v.contentY));
    rig.say("over_days_inner", Math.round(r.contentY));
    rig.say("over_days_at", rig.memo.at());
    rig.say("pin", Math.round(v.pinGap));
},
"""


def shaped(days, word, root):
    out = os.path.join(root, f"plan-{days}-{word}")
    cmd = [
        sys.executable,
        "-I",
        "-B",
        os.path.join(TOOLS, "plan_shapes.py"),
        sample(),
        out,
        str(days),
        "4",
        word,
        "100",
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


def run(data, width, height):
    work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(work, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(WHEEL)
    # the shapes are hand-made plans: read as saved, never held to plan-check again (D371)
    env = dict(os.environ, VITRUVIAN_PLANS_AS_SAVED="1")
    out = subprocess.run([BENCH, data, "plan", path, str(width), str(height)], capture_output=True, text=True, env=env)
    m = {"loops": [], "returncode": out.returncode}
    for line in out.stdout.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k == "qml_loop":
            m["loops"].append(v)
        else:
            m[k] = v
    return m


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ReadingColumnTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        # the window's least height (Panel's minimumSize): a long word from the agent can't fit beside one day
        cls.tall = run(shaped(1, "long", root), 1280, 560)
        cls.fits = run(shaped(3, "short", root), 1280, 774)

    def test_both_journeys_ran_in_two_columns_with_no_loop(self):
        for m in (self.tall, self.fits):
            self.assertEqual(m["returncode"], 0)
            self.assertEqual(m["loops"], [])
            self.assertEqual(m["two"], "true")

    def test_a_column_taller_than_the_window_scrolls_on_its_own(self):
        self.assertEqual(self.tall["own"], "true")
        self.assertGreater(int(self.tall["over_column_inner"]), 0)
        self.assertEqual(self.tall["over_column_page"], "0")

    def test_at_its_end_the_wheel_goes_on_to_the_page(self):
        self.assertGreater(int(self.tall["page_max"]), 0)
        self.assertEqual(self.tall["column_end"], "true")
        self.assertGreater(int(self.tall["past_end_page"]), 0)

    def test_over_the_days_the_page_scrolls_and_the_column_holds_its_place(self):
        for m in (self.tall, self.fits):
            self.assertGreater(int(m["over_days_page"]), 0)
            self.assertEqual(m["over_days_inner"], "0")
            self.assertGreaterEqual(int(m["over_days_at"]), 0)

    def test_a_column_that_fits_never_scrolls_on_its_own(self):
        self.assertEqual(self.fits["own"], "false")
        self.assertEqual(self.fits["over_column_inner"], "0")


if __name__ == "__main__":
    unittest.main()
