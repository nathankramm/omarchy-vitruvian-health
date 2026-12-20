"""The Plan tab never freezes the shell (round 34b; the owner, 2026-11-16: "vitruvian is freezing. happed 3 times when
looking at it", Hyprland's "Application Not Responding" on the Plan tab at 1280 × 774 and 150%). A row's name was
measured with the gap a stacked row leaves out, which the measure decided, and a hidden layout measured its progression
without the kind column a shown one has: the measures fed the layout chosen from them. Every Plan journey here runs on
the owner's shape (3 days of 4 exercises, tools/plan_shapes.py), offscreen through tools/journey-bench.sh: no binding
loop anywhere; the UI thread never holds itself past 50 ms while the card ticks and reloads, the window is dragged
and zoomed with the real keys, for a minute (its own time, never the time it waited for a CPU, and longer as this
machine runs slower now: round 52, D460); the columns never change at a fixed size, whatever order the window's size
and the plan arrive in; and the owner's window shows the days beside the reading column (D352). Round 37: one layout,
so nothing is laid out hidden; a long plan's days are made, and take a step of the zoom, a day an event-loop turn."""

import os
import subprocess
import sys
import tempfile
import unittest

from test_seamless import BENCH, HAS_SHELL, NEEDS, sample

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import plan_layouts  # noqa: E402

OWNERS = (1280, 774)
# the days beside the reading column there for the owner's shape (D352)
OWNERS_COLUMNS = "2"
# what every journey here reads: how long the UI thread held itself, as the clock saw it and how fast the thread runs
# now (plan_layouts.HELD, D460), how often the layout shown changed, and the card read again as the engine reads it
# while a job runs (a new object, the status line on)
PROBE = (
    """
function () {
    var eng = null;
    for (var i = 0; i < panel.data.length; i++) {
        var d = panel.data[i];
        if (d && d.refresh !== undefined && d.card !== undefined) eng = d;
    }
    rig.memo.eng = eng; rig.memo.tick = 0; rig.memo.timers = [];
"""
    + plan_layouts.HELD
    + """
    rig.memo.changes = 0;
    rig.view().twoColumnsChanged.connect(function () { rig.memo.changes += 1; });
    rig.memo.reload = function () {
        var c = JSON.parse(JSON.stringify(rig.memo.eng.card));
        rig.memo.tick += 1;
        var share = rig.memo.tick % 100;
        var said = "Importing export.zip · " + share + "%";
        c.activity = { kind: "import", running: true, text: said, progress: share / 100 };
        rig.memo.eng.card = c;
    };
    rig.memo.every = function (ms, fn) {
        var t = Qt.createQmlObject("import QtQuick; Timer { repeat: true; running: true }", rig);
        t.interval = ms; t.triggered.connect(fn); rig.memo.timers.push(t); return t;
    };
    rig.memo.stop = function () { rig.memo.timers.forEach(function (t) { t.stop(); }); rig.memo.timers = []; };
    // the job ends: its line goes
    rig.memo.done = function () {
        var c = JSON.parse(JSON.stringify(rig.memo.eng.card));
        delete c.activity;
        rig.memo.eng.card = c;
    };
},
"""
)

REPORT = (
    """
function () { var v = rig.view();"""
    + plan_layouts.HELD_SAID
    + """    rig.say("changes", rig.memo.changes); rig.say("columns", v.twoColumns ? 2 : 1); },
"""
)

# a minute at the owner's size: the card every 2 s, and every 400 ms as an import's status file changes, the pointer
# crossing the rows; then the job ends and its line goes
TICKS = (
    'function () { panel.go("plan"); }, 3000,'
    + PROBE
    + """
function () {
    rig.memo.every(2000, rig.memo.reload);
    rig.memo.every(400, rig.memo.reload);
    var y = 0;
    rig.memo.every(50, function () {
        y = (y + 37) % Math.max(1, rig.win.contentItem.height);
        ev.mouseMove(rig.win.contentItem, 300 + (y % 600), y);
    });
},
50000,
function () { rig.memo.stop(); rig.memo.done(); },
10000,
"""
    + REPORT
)

# a minute of everything at once: the card ticking and reloading, the window dragged narrower and wider, and the zoom
# stepped with the real keys, Ctrl + and Ctrl −; then back to 100% and the owner's width, and the job's line goes
MIXED = (
    'function () { panel.go("plan"); }, 3000,'
    + PROBE
    + """
function () {
    rig.memo.every(2000, rig.memo.reload);
    rig.memo.every(400, rig.memo.reload);
    var w = 1244, dir = -1;
    rig.memo.drag = rig.memo.every(16, function () {
        w += dir * 3;
        if (w < 980 || w > 1500) dir = -dir;
        rig.view().parent.width = w;
    });
},
20000,
function () { rig.memo.drag.stop(); rig.view().parent.width = 1244; var n = 0;
    rig.memo.every(1500, function () {
        rig.key(n % 6 < 3 ? Qt.Key_Equal : Qt.Key_Minus, Qt.ControlModifier);
        n += 1;
    });
},
27000,
function () { rig.memo.stop(); rig.key(Qt.Key_0, Qt.ControlModifier); rig.memo.every(2000, rig.memo.reload); },
10000,
function () { rig.memo.stop(); rig.memo.done(); },
3000,
"""
    + REPORT
)

# the plan made while the window takes its size: at once, a moment in, and later, as the compositor makes it full
# screen; and the window swept from 900 to 1700 px a pixel at a time
OPENED = """
function () { panel.go("body"); }, 1500,
function () { rig.memo.loader = rig.view().parent; rig.memo.loader.width = 1064; panel.go("plan");
    rig.later(@DELAY@, function () { rig.memo.loader.width = 1244; }); },
4000,
function () { var v = rig.view(); rig.say("columns", v.twoColumns ? 2 : 1); },
"""

SWEEP = (
    'function () { panel.go("plan"); }, 3000,'
    + PROBE
    + """
function () {
    var w = 900;
    var t = rig.memo.every(30, function () { rig.view().parent.width = w; w += 1; if (w > 1700) t.stop(); });
},
26000,
function () { rig.view().parent.width = 1244; },
2000,
"""
    + REPORT
)

# every copy of a day, a row and the sections: one layout paints each once and lays out nothing hidden
COPIES = """
function () { panel.go("plan"); }, 3000,
function () {
    var days = 0, rows = 0, sections = 0;
    rig.each(rig.view().contentItem, function (it) {
        if (it.objectName === "plan-day") days += 1;
        if (it.objectName === "plan-exercise") rows += 1;
        if (it.room !== undefined && it.source !== undefined && it.spacing !== undefined) sections += 1;
    });
    var plan = rig.view().plan;
    rig.say("copies", days + "," + rows + "," + sections);
    var rows = plan.sessions.reduce(function (n, s) { return n + s.exercises.length; }, 0);
    rig.say("plan_has", plan.sessions.length + "," + rows + ",1");
},
"""

# the owner's window as it opens: its columns, its scrolling and its empty share
# the sample's import result stays under the header until it is closed (round 78, D587): closed first, as the person
# would, so the page is measured as round 77 measured it, with no notice above it
OPEN = """
function () {
    if (panel.card.activity && panel.card.activity.id)
        panel.closeNotice(panel.card.activity.id);
    panel.go("plan");
},
{ until: function () { return !panel.card.activity || panel.card.activity.text === ""; }, timeout: 30000 },
3000,
function () {
    var v = rig.view();
    rig.say("columns", v.twoColumns ? 2 : 1);
    rig.say("screens", ((v.contentHeight + v.bottomMargin) / v.height).toFixed(3));
    rig.say("empty", rig.emptyShare().toFixed(3));
},
"""


def run(data, steps, scale, timeout=900):
    """{key: value} and the binding loops the log named."""
    work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(work, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(steps)
    # the owner's shape is a hand-made plan: read as saved, never held to plan-check again (D371)
    env = dict(os.environ, JOURNEY_TIMEOUT=str(timeout), QT_SCALE_FACTOR=scale, VITRUVIAN_PLANS_AS_SAVED="1")
    out = subprocess.run([BENCH, data, "plan", path, *map(str, OWNERS)], capture_output=True, text=True, env=env)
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
class PlanTabFreezeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        data = plan_layouts.shape(sample(), root, 3, 4, "short", 100)
        cls.ticks = run(data, TICKS, "1.5")
        cls.mixed = run(data, MIXED, "1.5")
        cls.sweep = run(data, SWEEP, "1")
        cls.opened = {delay: run(data, OPENED.replace("@DELAY@", str(delay)), "1.5") for delay in (0, 30, 250)}
        cls.open = {scale: run(data, OPEN, scale) for scale in ("1", "1.5")}
        cls.copies = run(data, COPIES, "1.5")
        cls.all = [cls.ticks, cls.mixed, cls.sweep, *cls.opened.values(), *cls.open.values(), cls.copies]

    def test_every_journey_finished(self):
        for m in self.all:
            self.assertEqual(m["returncode"], 0)
            self.assertTrue("columns" in m or "copies" in m)

    def test_no_binding_loop_in_any_plan_journey(self):
        for m in self.all:
            self.assertEqual(m["loops"], [])

    def test_the_ui_thread_never_holds_itself_past_50_ms_for_a_minute(self):
        for name, m in (("ticks", self.ticks), ("mixed", self.mixed), ("sweep", self.sweep)):
            with self.subTest(journey=name):
                self.assertLessEqual(float(m["held_ms"]), plan_layouts.limit(m), m)

    def test_the_columns_never_change_at_a_fixed_size(self):
        self.assertEqual(self.ticks["changes"], "0")
        self.assertEqual(self.ticks["columns"], OWNERS_COLUMNS)

    def test_the_same_columns_whatever_order_the_size_arrives_in(self):
        for delay, m in self.opened.items():
            with self.subTest(delay=delay):
                self.assertEqual(m["columns"], OWNERS_COLUMNS)

    def test_back_at_the_owners_size_and_100_percent_it_is_the_same_again(self):
        self.assertEqual(self.mixed["columns"], OWNERS_COLUMNS)
        self.assertEqual(self.sweep["columns"], OWNERS_COLUMNS)

    def test_each_day_row_and_section_is_laid_out_once(self):
        # round 34b: four layouts were laid out, hidden, to choose among; one layout lays out nothing hidden
        self.assertEqual(self.copies["copies"], self.copies["plan_has"])

    def test_the_owners_window_shows_the_days_beside_the_reading_column(self):
        for scale, m in self.open.items():
            with self.subTest(scale=scale):
                self.assertEqual(m["columns"], OWNERS_COLUMNS)
                # every row one line costs a little scrolling, about a tenth of a screen (D330), and Focus is a line of
                # the setup since round 37 (D352), about 20 px of the window's 664 more; since round 43 the
                # read-it-yourself line names the sample's two holds (D431, D433), two lines, about 30 px more
                self.assertLessEqual(float(m["screens"]), 1.18)


if __name__ == "__main__":
    unittest.main()
