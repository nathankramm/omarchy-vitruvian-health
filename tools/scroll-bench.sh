#!/usr/bin/env bash
# tools/scroll-bench.sh VIEW DATA: how far one window view scrolls, and its frame time (D148).
#
# Offscreen like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). First
# scrolls 1 px a frame for 120 frames and reads Qt's frame timings (QSG_RENDER_TIMING; the
# software renderer, so slower than the live GPU), and each frame's own work: the CPU time the UI
# thread, which renders here, ran between two frames (its schedstat), never the time it waited for a
# CPU, with work_ms, a fixed piece of JavaScript's CPU time, for how fast the thread runs now
# (round 57, R54-5, as D460). Then, each from the top: a notch up; one notch;
# five notches 60 ms apart (real wheel events, QtTest's TestEvent: 120 per notch, no scroll
# phase); twenty touchpad events of 2 px each through VScroll.wheel (TestEvent cannot send a scroll
# phase). The view needs 750 px of room. Prints key=value lines: content_h, view_h, notch_step,
# swipe_gain, work_ms, frame_cpu_ms_max, frame_ms_mean, frame_ms_max, frames, top_px, notch_px,
# spin5_px, swipe40_px.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample" --overflow
#     tools/scroll-bench.sh records "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source tools/bench-rig.sh
[[ $# == 2 ]] || { echo "usage: tools/scroll-bench.sh VIEW DATA" >&2; exit 2; }
view=$1 data=$2
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "scroll-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "scroll-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-scroll-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
rig_engine "$work"
cat >"$work/cfg/shell.qml" <<QML
import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var flick: null
    property var win: null
    // @RIG@
    TestEvent { id: ev }
    // the UI thread's time on a CPU (the thread group leader's schedstat, D460): what a frame's work costs, whatever
    // else the machine runs
    FileView { id: sched; blockLoading: true; path: "/proc/self/schedstat" }
    function ran() { sched.reload(); sched.waitForJob(); return Number(sched.text().split(" ")[0]) / 1e6; }
    // the same fixed work as tools/plan_layouts.py's HELD, so its WORK_MS holds here: how fast the thread runs now
    property var works: []
    function work() {
        var before = rig.ran(), x = 0;
        for (var i = 0; i < 200000; i++) x = (x + i * 7) % 1000003;
        rig.works.push(rig.ran() - before);
        return x;
    }
    property real lastRan: 0
    property real frameCpuMax: 0
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "$view", "units": "auto"}))
    }
    function find(item) {
        if (!item) return null;
        if (item.flickableDirection !== undefined && item.contentHeight > item.height) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i]); if (f) return f; }
        return null;
    }
    function notch(dy) { ev.mouseWheel(rig.flick, rig.flick.width / 2, rig.flick.height / 2, Qt.NoButton, Qt.NoModifier, 0, dy, -1); }
    // waits until the view has stopped moving, then runs the next step
    function settle(then) { settleTimer.then = then; settleTimer.last = -1; settleTimer.start(); }
    Timer { id: settleTimer; property var then; property real last: -1; interval: 150; repeat: true
        onTriggered: { if (rig.flick.contentY === last && !rig.flick.moving) { stop(); then(); } last = rig.flick.contentY; } }
    function report(key) { console.log("BENCH " + key + "=" + Math.round(rig.flick.contentY)); }
    // each step starts at the top, so a view needs only the longest step's room (750 px)
    function fromTop(then) { rig.flick.contentY = 0; rig.settle(then); }
    // once the window is up and its first card read, however long a busy machine takes (D468)
    Component.onCompleted: rig.whenUp(function () {
        rig.flick = rig.find(rig.win.contentItem);
        if (!rig.flick) { console.log("BENCH error=the view does not scroll"); Qt.quit(); return; }
        console.log("BENCH content_h=" + Math.round(rig.flick.contentHeight));
        console.log("BENCH view_h=" + Math.round(rig.flick.height));
        console.log("BENCH notch_step=" + rig.flick.notchStep);
        console.log("BENCH swipe_gain=" + rig.flick.swipeGain);
        for (var k = 0; k < 5; k++) rig.work();
        var w = rig.works.slice().sort(function (a, b) { return a - b; });
        console.log("BENCH work_ms=" + w[2].toFixed(3));
        console.log("BENCH frames start");
        rig.lastRan = rig.ran();
        frames.start();
    })
    FrameAnimation { id: frames; property int count: 0
        onTriggered: { var now = rig.ran(); rig.frameCpuMax = Math.max(rig.frameCpuMax, now - rig.lastRan); rig.lastRan = now;
            rig.flick.contentY = Math.min(rig.flick.contentHeight - rig.flick.height, rig.flick.contentY + 1);
            if (++count >= 120) { stop(); console.log("BENCH frames end");
                console.log("BENCH frame_cpu_ms_max=" + rig.frameCpuMax.toFixed(2)); rig.fromTop(rig.distances); } } }
    function distances() {
        rig.notch(120);
        rig.settle(function () { rig.report("top_px");
            rig.fromTop(function () { rig.notch(-120);
                rig.settle(function () { rig.report("notch_px"); rig.fromTop(function () { spin.start(); }); }); }); });
    }
    Timer { id: spin; property int n: 0; interval: 60; repeat: true
        onTriggered: { rig.notch(-120); if (++n === 5) { stop(); rig.settle(function () { rig.report("spin5_px"); rig.fromTop(function () { swipe.start(); }); }); } } }
    Timer { id: swipe; property int n: 0; interval: 8; repeat: true
        onTriggered: {
            if (rig.flick.wheel) rig.flick.wheel(-2, -24, n === 0 ? Qt.ScrollBegin : Qt.ScrollUpdate);
            if (++n === 20) { stop(); rig.settle(function () { rig.report("swipe40_px"); console.log("BENCH done"); Qt.quit(); }); }
        } }
}
QML
rig_waits "$work/cfg/shell.qml" "$work"
rig_watch "$work"
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen QSG_RENDER_TIMING=1 \
  QT_LOGGING_RULES="qt.scenegraph.time.renderloop=true" \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 600 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
rig_unwatch
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
/usr/bin/python3 -I - "$work/log" <<'PY'
import re
import sys

lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
inside, times = False, []
for line in lines:
    if "BENCH frames start" in line:
        inside = True
    elif "BENCH frames end" in line:
        inside = False
    elif inside and (m := re.search(r"Frame rendered .* in (\d+)ms", line)):
        times.append(int(m.group(1)))
if times:
    print("frame_ms_mean=%.1f" % (sum(times) / len(times)))
    print("frame_ms_max=%d" % max(times))
print("frames=%d" % len(times))
PY
grep -q 'BENCH done' "$work/log" || { echo "scroll-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
