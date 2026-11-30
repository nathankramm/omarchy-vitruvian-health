"""tools/plan_layouts.py SAMPLE [OUT.tsv [OUT.json]]: the Plan tab's one layout (D352) measured over round 36's matrix:
plans of 1 to 7 days with today's text and about twice it, at 760, 1100, 1280 and 1920 px wide and 80%, 100% and 150%,
each in the real window offscreen (tools/journey-bench.sh). For each case: the columns and what decides them (the widest
row on one line, measured on what is painted, beside the gutter and 50 characters), where the days and the reading
column sit, the layout rules, the reading column's place with the window scrolled to the middle and the end by the
wheel's own path, the window dragged across the width where the columns change, the longest time the UI thread held
itself through all of it (D460), and any binding loop. SAMPLE is a sample folder (tools/sample_fixture.py). Not
shipped."""

import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.join(TOOLS, "journey-bench.sh")
SHAPES = os.path.join(TOOLS, "plan_shapes.py")
# round 36 (the owner, item 6b): 1 to 7 days, the owner's 4 exercises a day (more on the longest weeks), today's text
# and about twice it, at 760, 1100, 1280 and 1920 px wide and 80%, 100% and 150%
PLANS = [(1, 4), (2, 4), (3, 4), (4, 4), (5, 5), (6, 6), (7, 8)]
WORDS = ("short", "long")
WINDOWS = [(760, 620), (1100, 760), (1280, 774), (1920, 1080)]
ZOOMS = (80, 100, 150)
OWNERS = ((3, 4), (1280, 774), 100)
# the longest the UI thread may hold itself, at this machine's full speed: three frames, well under Hyprland's "not
# responding" (round 34b)
STALL_MS = 50
# the CPU time of HELD's fixed piece of work at this machine's full speed, on AC power and idle (round 52, D460): a
# slower CPU, throttled on battery or shared with a busy machine's other work, takes longer over the plan's work by as
# much as over this, so the limit grows with it, and never shrinks under STALL_MS
WORK_MS = 0.97

# how long the UI thread held itself (D460): a 4 ms timer's longest gap less the time the thread waited for a CPU, from
# the kernel's schedstat for it (/proc/self/schedstat, the thread group leader's, Quickshell's UI thread), so a busy
# machine's other work never counts as the plan's; the gap as the clock saw it; and the CPU time of a fixed piece of
# JavaScript, timed five times at the start and every 2 s, never inside a gap the probe reads: how fast the thread runs
# now. rig.memo.restart() counts afresh from there
HELD = """
    var file = 'import Quickshell.Io; FileView { blockLoading: true; path: "/proc/self/schedstat" }';
    var sched = Qt.createQmlObject(file, rig);
    rig.memo.sched = function () {
        sched.reload(); sched.waitForJob();
        var f = sched.text().split(" ");
        return { ran: Number(f[0]) / 1e6, waited: Number(f[1]) / 1e6 };
    };
    rig.memo.work = function () {
        var before = rig.memo.sched().ran, x = 0;
        for (var i = 0; i < 200000; i++) x = (x + i * 7) % 1000003;
        rig.memo.works.push(rig.memo.sched().ran - before);
        return x;
    };
    rig.memo.works = [];
    for (var k = 0; k < 5; k++) rig.memo.work();
    rig.memo.restart = function () {
        rig.memo.stall = 0; rig.memo.held = 0; rig.memo.last = Date.now(); rig.memo.waited = rig.memo.sched().waited;
    };
    rig.memo.restart();
    var probe = Qt.createQmlObject("import QtQuick; Timer { interval: 4; repeat: true; running: true }", rig);
    probe.triggered.connect(function () {
        var n = Date.now(), now = rig.memo.sched();
        var gap = n - rig.memo.last;
        rig.memo.stall = Math.max(rig.memo.stall, gap);
        rig.memo.held = Math.max(rig.memo.held, gap - (now.waited - rig.memo.waited));
        rig.memo.last = n; rig.memo.waited = now.waited;
    });
    var timing = Qt.createQmlObject("import QtQuick; Timer { interval: 2000; repeat: true; running: true }", rig);
    timing.triggered.connect(function () {
        rig.memo.work();
        rig.memo.last = Date.now(); rig.memo.waited = rig.memo.sched().waited;
    });
"""
# what it read: held_ms, stall_ms and work_ms, the middle of the times the work ran
HELD_SAID = """
    rig.say("held_ms", rig.memo.held.toFixed(1)); rig.say("stall_ms", rig.memo.stall);
    var w = rig.memo.works.slice().sort(function (a, b) { return a - b; });
    rig.say("work_ms", w[Math.floor(w.length / 2)].toFixed(3));
"""


def limit(m):
    """STALL_MS at this machine's full speed, longer as the UI thread runs slower now (WORK_MS)."""
    return STALL_MS * max(1.0, float(m["work_ms"]) / WORK_MS)


# from the plan's first measure to the journey's end
PROBE = (
    """
function () {
    rig.memo.timers = [];"""
    + HELD
    + """
    rig.memo.every = function (ms, fn) {
        var t = Qt.createQmlObject("import QtQuick; Timer { repeat: true; running: true }", rig);
        t.interval = ms; t.triggered.connect(fn); rig.memo.timers.push(t); return t;
    };
    rig.memo.stop = function () { rig.memo.timers.forEach(function (t) { t.stop(); }); rig.memo.timers = []; };
    rig.memo.top = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0).y; };
    rig.memo.left = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0).x; };
},
"""
)

# where the plan sits as it opens: its columns, the widest painted row, the days' and the sections' places, the setup
# block's focus line and rule
OPENED = """
function () {
    var v = rig.view(), top = rig.memo.top, left = rig.memo.left;
    rig.say("two", v.twoColumns);
    // the bench passes on lower-case keys only
    var keys = { plan_width: "planWidth", gutter: "gutter", side_least: "sideLeast", side_most: "sideMost",
        rows_need: "rowsNeed", left_width: "leftWidth", side_width: "sideWidth", pin_gap: "pinGap" };
    for (var k in keys) rig.say(k, v[keys[k]]);
    rig.say("screens", ((v.contentHeight + v.bottomMargin) / v.height).toFixed(3));
    // the widest row as painted: from its day's left to the end of its rest and reserve, or of its dose
    var days = rig.allNamed("plan-day"), widest = 0;
    days.forEach(function (day) {
        rig.within(day, "plan-exercise").forEach(function (row) {
            var ends = rig.within(row, "plan-details").concat(rig.within(row, "plan-dose"));
            ends.forEach(function (e) {
                var w = e.joinedLine === true ? e.childrenRect.width
                    : Math.min(e.width, e.contentWidth + e.leftPadding);
                widest = Math.max(widest, left(e) + w - left(day));
            });
        });
    });
    rig.say("painted_rows", widest.toFixed(1));
    rig.say("days", days.length);
    rig.say("days_x", days.map(function (d) { return Math.round(left(d)); }).join(","));
    rig.say("days_y", days.map(function (d) { return Math.round(top(d)); }).join(","));
    var right = rig.byName(v.twoColumns ? "plan-right" : "plan-rest");
    rig.say("right_x", right ? Math.round(left(right)) : -1);
    rig.say("right_y", right ? Math.round(top(right)) : -1);
    rig.say("view_x", Math.round(left(v)));
    rig.say("view_y", Math.round(top(v)));
    var labels = [];
    rig.each(right, function (it) {
        var label = it.font !== undefined && it.font.capitalization === Font.AllUppercase;
        if (label && it.text !== undefined && rig.shownChain(it))
            labels.push(rig.plainOf(it.text) + "@" + Math.round(top(it)));
    });
    rig.say("sections", labels.join(","));
    var focus = rig.byName("plan-focus"), rule = rig.byName("plan-setup-rule");
    rig.say("focus_y", focus && focus.visible ? Math.round(top(focus)) : -1);
    rig.say("focus_in_header", focus !== null && focus.parent === rig.byName("setup-line").parent);
    rig.say("rule_y", rule && rule.visible ? Math.round(top(rule)) : -1);
    rig.say("rule_w", rule && rule.visible ? Math.round(rule.width) : -1);
    rig.say("body_w", Math.round(rig.byName("plan-body").width));
    rig.layout("plan");
    // the rule's own measuring held the thread, not the tab: the stall is counted from here
    rig.memo.restart();
},
"""

# the window scrolled by the wheel's own path, a notch at a time, to the middle and then the end: where the reading
# column's top sits in the window each time, and how tall its own view is
SCROLLED = """
function () { var v = rig.view(); rig.memo.target = v.maxY / 2;
    rig.memo.wheel = rig.memo.every(60, function () {
        if (v.contentY < rig.memo.target - 1) v.wheel(0, -120, Qt.NoScrollPhase); }); },
@MID@,
function () { rig.memo.wheel.stop(); var v = rig.view(), r = rig.byName(v.twoColumns ? "plan-right" : "plan-rest");
    rig.say("mid_scrolled", Math.round(v.contentY));
    rig.say("mid_right_y", r ? Math.round(rig.memo.top(r) - rig.memo.top(v)) : -1);
    rig.say("mid_right_h", r ? Math.round(r.height) : -1);
    rig.say("mid_right_tall", r ? Math.round(r.contentHeight) : -1);
    rig.memo.target = v.maxY;
    rig.memo.wheel = rig.memo.every(60, function () {
        if (v.contentY < rig.memo.target - 1) v.wheel(0, -120, Qt.NoScrollPhase); }); },
@MID@,
function () { rig.memo.wheel.stop(); var v = rig.view(), r = rig.byName(v.twoColumns ? "plan-right" : "plan-rest");
    rig.say("end_scrolled", Math.round(v.contentY)); rig.say("end_max", Math.round(v.maxY));
    rig.say("end_right_y", r ? Math.round(rig.memo.top(r) - rig.memo.top(v)) : -1);
    rig.say("end_right_bottom", r ? Math.round(rig.memo.top(r) + r.height - rig.memo.top(v)) : -1);
    rig.say("view_h", Math.round(v.height));
    var last = rig.allNamed("plan-day").slice(-1)[0];
    rig.say("end_days_bottom", last ? Math.round(rig.memo.top(last) + last.height - rig.memo.top(v)) : -1);
    v.contentY = 0; },
600,
"""

# the window dragged from 700 px to its own width again, 4 px every 16 ms, through the width where the columns change,
# then the columns again at its own width
DRAGGED = """
function () { var v = rig.view(), w = 700, own = v.parent.width; rig.memo.own = own; rig.memo.flips = 0;
    var was = v.twoColumns;
    v.twoColumnsChanged.connect(function () { rig.memo.flips += 1; });
    rig.memo.drag = rig.memo.every(16, function () {
        v.parent.width = w; w += 4;
        if (w > own) { rig.memo.drag.stop(); v.parent.width = own; } }); },
@DRAG@,
function () { var v = rig.view(); rig.say("drag_flips", rig.memo.flips); rig.say("two_after", v.twoColumns); },
"""

REPORT = (
    """
function () { rig.memo.stop();"""
    + HELD_SAID
    + """},
"""
)


def journey(width):
    # a wheel notch every 60 ms: the longest plan at 150% scrolls about 20 screens, a notch about a fifth of one
    drag_ms = int((max(0, width - 700) / 4) * 16 + 800)
    return (
        'function () { panel.go("plan"); }, 3000,'
        + PROBE
        + OPENED
        + SCROLLED.replace("@MID@", "4000")
        + DRAGGED.replace("@DRAG@", str(drag_ms))
        + REPORT
    )


def measure(folder, width, height, scale="1"):
    """{key: value} from one journey; layout_issue lines gathered under "issues", binding loops under "loops"."""
    work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    path = os.path.join(work, "journey.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(journey(width))
    # the shapes are hand-made plans: read as saved, never held to plan-check again (plan_recheck.AS_SAVED, D371)
    env = dict(os.environ, QT_SCALE_FACTOR=scale, VITRUVIAN_PLANS_AS_SAVED="1")
    argv = [BENCH, folder, "plan", path, str(width), str(height)]
    out = subprocess.run(argv, capture_output=True, text=True, env=env)
    # one launch in a hundred under load doesn't finish: once more before it counts
    if out.returncode != 0:
        out = subprocess.run(argv, capture_output=True, text=True, env=env)
    m = {"issues": [], "loops": [], "returncode": out.returncode}
    for line in out.stdout.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k == "layout_issue":
            m["issues"].append(v)
        elif k == "qml_loop":
            # a binding that fed itself (round 34b): the live window froze on one
            m["loops"].append(v)
        else:
            m[k] = v
    return m


def shape(sample, root, days, exercises, word, zoom):
    out = os.path.join(root, f"plan-{days}x{exercises}-{word}-z{zoom}")
    cmd = [sys.executable, "-I", "-B", SHAPES, sample, out, str(days), str(exercises), word, str(zoom)]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


def matrix(sample, root, jobs=4):
    """[(case, measures)] over every plan, word, window and zoom."""
    cases = [(p, w, win, z) for p in PLANS for w in WORDS for win in WINDOWS for z in ZOOMS]
    folders = {(p, w, z): shape(sample, root, *p, w, z) for p in PLANS for w in WORDS for z in ZOOMS}

    def one(case):
        p, w, win, z = case
        return case, measure(folders[(p, w, z)], *win)

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(one, cases))
    return [alone(case, m, folders) for case, m in results]


def alone(case, m, folders):
    """A hold over the limit, measured with the matrix's own journeys running beside it, is measured again alone. The
    first measure is kept as held_beside."""
    if "work_ms" not in m or float(m.get("held_ms", "0")) <= limit(m):
        return case, m
    p, w, win, z = case
    again = measure(folders[(p, w, z)], *win)
    again["held_beside"] = m.get("held_ms")
    return case, again


def rows(results):
    """The report: one line per case."""
    keys = (
        "two",
        "planWidth",
        "rowsNeed",
        "painted_rows",
        "leftWidth",
        "sideWidth",
        "screens",
        "mid_right_y",
        "end_right_y",
        "drag_flips",
        "held_ms",
        "stall_ms",
        "work_ms",
    )
    out = ["plan\tword\twindow\tzoom\t" + "\t".join(keys) + "\tissues\tloops"]
    for (p, w, win, z), m in results:
        # a plan's headings share one size (D196): that note is no rule there
        issues = len([i for i in m["issues"] if " heading: " not in i])
        line = [f"{p[0]}x{p[1]}", w, f"{win[0]}x{win[1]}", f"{z}%"] + [m.get(k, "?") for k in keys]
        out.append("\t".join(line + [str(issues), str(len(m["loops"]))]))
    return out


def main(argv):
    if not argv:
        sys.exit(__doc__)
    root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    results = matrix(argv[0], root)
    report = rows(results)
    if len(argv) > 2:
        with open(argv[2], "w", encoding="utf-8") as f:
            json.dump([{"case": [list(p), w, list(win), z], "measures": m} for (p, w, win, z), m in results], f)
    if len(argv) > 1:
        with open(argv[1], "w", encoding="utf-8") as f:
            f.write("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main(sys.argv[1:])
