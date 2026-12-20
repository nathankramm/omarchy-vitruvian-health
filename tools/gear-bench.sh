#!/usr/bin/env bash
# tools/gear-bench.sh DATA [SHOT]: "Don't have this" under a real pointer and real Tab presses, offscreen (D186).
#
# Like tools/records-bench.sh (nothing installed, nothing on screen, a COPY of DATA). Opens the Plan tab at the
# window's narrowest, WIDTH px (default 760), with the first exercise's workaround made long enough to wrap, since
# a line that fits never shows a shift. Reads each link at rest; moves the pointer over a row, to its far end and
# its last line, then off it; walks the links with Tab and Shift+Tab; asks and cancels on a two-item exercise with
# the keyboard alone; takes an item out with Space. Prints key=value lines. wrapped_lines counts the equipment lines
# over one line, and *_shifted says whether any row or equipment line moved against the layout at rest. With SHOT
# it saves SHOT-rest.png, SHOT-hover.png and SHOT-focus.png.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/gear-bench.sh "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source tools/bench-rig.sh
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/gear-bench.sh DATA [SHOT]" >&2; exit 2; }
data=$1 shot=$(realpath -m "${2:-/dev/null}")
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "gear-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "gear-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-gear-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
rig_engine "$work"
/usr/bin/python3 -I -B - "$work/data/plans" <<'PY'
import glob
import json
import sys

LONG = "elbows tucked and the bar kept low over the chest, a slow lowering, never overhead, which spares the left shoulder"
for path in glob.glob(f"{sys.argv[1]}/*.json"):
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)
    plan["sessions"][0]["exercises"][0]["workaround"] = LONG
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f)
PY
cat >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import QtTest
import Quickshell
import qs.Commons as Commons
import "plugin/qml" as V
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    property var win: null
    property string shot: "SHOT"
    property string atRest: ""
    property var links: []
    property int seen: 0
    property bool allInView: true
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "plan", "units": "us"}))
    }
    function each(item, fn) {
        if (!item) return;
        fn(item);
        for (var i = 0; i < item.children.length; i++) rig.each(item.children[i], fn);
    }
    function all(name) {
        var out = [];
        rig.each(rig.win.contentItem, function (it) { if (it.objectName === name) out.push(it); });
        return out;
    }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    // @RIG@
    function steps(list) {
        if (list.length === 0) return;
        var step = list[0];
        if (typeof step === "number") { rig.later(step, function () { rig.steps(list.slice(1)); }); return; }
        step();
        rig.later(250, function () { rig.steps(list.slice(1)); });
    }
    function scroller(item) {
        for (var it = item; it; it = it.parent) if (it.contentY !== undefined) return it;
        return null;
    }
    // where every row and equipment line sits in the scrolled content, whatever the scroll
    function layout() {
        var view = rig.scroller(rig.links[0]);
        var out = [];
        rig.all("plan-exercise").concat(rig.all("gear-line")).forEach(function (it) {
            var at = it.mapToItem(view.contentItem, 0, 0);
            out.push([at.x, at.y, it.width, it.height].join(","));
        });
        return out.join(";");
    }
    function shifted() { return rig.layout() !== rig.atRest; }
    // a line's lines: a text's own, or a line of pieces' rows
    function lines(t) {
        if (t.lineCount !== undefined) return t.lineCount;
        var tops = {}, n = 0;
        for (var i = 0; i < t.children.length; i++) {
            var c = t.children[i];
            if (c.lineCount === undefined && c.children && c.children.length) c = c.children[0];
            if (c.lineCount === undefined || !c.visible) continue;
            n = Math.max(n, c.lineCount);
            tops[Math.round(c.y)] = true;
        }
        return Math.max(n, Object.keys(tops).length);
    }
    // the links of rows with no gray line: the name says the equipment, and the agent wrote no note
    function bare() {
        return rig.links.filter(function (l) {
            var gray = false;
            rig.each(rig.rowOf(l), function (it) { if (it.objectName === "gear-line" && it.visible) gray = true; });
            return !gray;
        });
    }
    function rowOf(link) {
        for (var it = link; it; it = it.parent) if (it.objectName === "plan-exercise") return it;
        return null;
    }
    function onWindow(item, x, y) { return item.mapToItem(rig.win.contentItem, x, y); }
    function pointAt(item, x, y) {
        var at = rig.onWindow(item, x, y);
        ev.mouseMove(rig.win.contentItem, at.x, at.y, -1, Qt.NoButton, Qt.NoModifier);
    }
    function offRows() { ev.mouseMove(rig.win.contentItem, 2, 2, -1, Qt.NoButton, Qt.NoModifier); }
    function tab() { ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1); }
    function backTab() { ev.keyClick(Qt.Key_Backtab, Qt.ShiftModifier, -1); }
    function focused() { return rig.links.indexOf(rig.links.filter(function (l) { return l.activeFocus; })[0]); }
    function inView(item) {
        var view = rig.scroller(item);
        var top = item.mapToItem(view, 0, 0).y;
        return top >= 0 && top + item.height <= view.height;
    }
    function snap(name) {
        if (rig.shot === "/dev/null") return;
        rig.win.contentItem.children[0].grabToImage(function (result) { rig.say("shot_" + name, result.saveToFile(rig.shot + "-" + name + ".png")); });
    }
    function twoItem() { return rig.links.filter(function (l) { return rig.rowOf(l).modelData.gear_ask !== ""; })[0]; }
    function oneItem() { return rig.links.filter(function (l) { return rig.rowOf(l).modelData.gear_ask === ""; })[0]; }
    function tabTo(link, then) {
        var hops = 0;
        function hop() {
            if (link.activeFocus || hops > 80) { then(); return; }
            hops += 1;
            rig.tab();
            rig.later(60, hop);
        }
        hop();
    }
    function walk(then) {
        var first = -1;
        function hop() {
            rig.tab();
            rig.later(60, function () {
                var at = rig.focused();
                if (at === first || rig.seen > 80) { then(); return; }
                if (first < 0) first = at;
                rig.seen += 1;
                rig.allInView = rig.allInView && at >= 0 && rig.inView(rig.rowOf(rig.links[at]));
                hop();
            });
        }
        hop();
    }
    function run() {
        rig.links = rig.all("gear-link").filter(function (l) { return l.text !== ""; });
        rig.say("links", rig.links.length);
        if (rig.links.length < 3) { rig.say("error", "too few links"); Qt.quit(); return; }
        var first = rig.links[0], second = rig.links[1];
        var row = rig.rowOf(first);
        rig.offRows();
        rig.steps([
            function () {
                rig.atRest = rig.layout();
                rig.say("rest_opacity", first.opacity);
                rig.say("rest_paints_nothing", rig.links.every(function (l) { return l.opacity === 0; }));
                rig.say("rest_in_tab_order", first.visible && first.activeFocusOnTab);
                rig.say("rest_name", first.Accessible.name);
                rig.say("wrapped_lines", rig.all("gear-line").filter(function (t) { return rig.lines(t) > 1; }).length);
                // every row that can lose an item has its link, with or without a gray line (round 20)
                rig.say("rows_with_link", rig.all("plan-exercise").filter(function (r) { return r.modelData.gear_link !== ""; }).length);
                rig.say("bare_rows_with_link", rig.bare().length);
                rig.say("window_width", Math.round(rig.win.width));
                rig.snap("rest");
            },
            function () { rig.pointAt(row, row.width - 3, 4); },
            function () {
                rig.say("hover_row_end_opacity", first.opacity);
                rig.say("hover_row_end_shifted", rig.shifted());
                rig.say("hover_others_hidden", rig.links.slice(1).every(function (l) { return l.opacity === 0; }));
                rig.snap("hover");
            },
            function () { rig.pointAt(row, 3, row.height - 2); },
            function () { rig.say("hover_last_line_opacity", first.opacity); },
            function () { rig.pointAt(first, first.width / 2, first.height / 2); },
            function () {
                rig.say("hover_link_opacity", first.opacity);
                rig.say("hover_link_accent", String(first.color) === String(Commons.Color.accent));
                rig.say("hover_link_shifted", rig.shifted());
            },
            function () { var b = rig.bare(); if (b.length) { var r = rig.rowOf(b[0]); rig.pointAt(r, 3, r.height - 2); } },
            function () {
                var b = rig.bare();
                rig.say("hover_bare_opacity", b.length ? b[0].opacity : -1);
                rig.say("hover_bare_shifted", rig.shifted());
            },
            function () { var r = rig.rowOf(second); rig.pointAt(r, r.width - 3, 4); },
            function () { rig.say("hover_next_row", first.opacity === 0 && second.opacity > 0); },
            function () { rig.offRows(); },
            function () { rig.say("away_opacity", first.opacity); rig.say("away_shifted", rig.shifted()); },
            function () { rig.tab(); },
            function () {
                rig.say("tab_focus", rig.focused());
                rig.say("tab_opacity", first.opacity);
                rig.say("tab_accent", String(first.color) === String(Commons.Color.accent));
                rig.say("tab_shifted", rig.shifted());
                rig.say("tab_name", first.Accessible.name);
                rig.say("tab_role_link", first.Accessible.role === Accessible.Link);
                rig.snap("focus");
            },
            function () { rig.tab(); },
            function () {
                rig.say("tab2_focus", rig.focused());
                rig.say("tab2_first_opacity", first.opacity);
                rig.say("tab2_second_opacity", second.opacity);
            },
            function () { rig.backTab(); },
            function () { rig.say("backtab_focus", rig.focused()); },
            function () { rig.walk(function () { rig.afterWalk(); }); }
        ]);
    }
    function afterWalk() {
        rig.say("walked", rig.seen);
        rig.say("walked_all_in_view", rig.allInView);
        var ask = rig.twoItem();
        if (!ask) { rig.say("error", "no two-item link"); Qt.quit(); return; }
        rig.tabTo(ask, function () {
            var row = rig.rowOf(ask);
            var picks = function () { var out = []; rig.each(row, function (it) { if (it.objectName === "gear-choice") out.push(it); }); return out; };
            var cancel = function () { var out = null; rig.each(row, function (it) { if (it.objectName === "gear-cancel") out = it; }); return out; };
            rig.steps([
                function () { ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1); },
                function () {
                    rig.say("ask_open", row.asking);
                    rig.say("ask_first_choice_focus", picks().length > 0 && picks()[0].activeFocus);
                    rig.say("ask_link_gone", ask.visible === false);
                },
                function () { rig.tab(); rig.tab(); },
                function () { rig.say("ask_cancel_focus", cancel().activeFocus); },
                function () { ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1); },
                function () {
                    rig.say("ask_closed", !row.asking);
                    rig.say("ask_link_focus_back", ask.activeFocus);
                },
                function () { rig.remove(); }
            ]);
        });
    }
    function remove() {
        var one = rig.oneItem();
        if (!one) { rig.say("error", "no one-item link"); Qt.quit(); return; }
        rig.say("remove_key", rig.rowOf(one).modelData.gear_choices[0].key);
        rig.tabTo(one, function () {
            rig.steps([
                function () { rig.say("remove_before", panel.card.plan.setup_changed === null); ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1); },
                1500,
                function () {
                    rig.say("remove_after", panel.card.plan.setup_changed !== null);
                    console.log("BENCH done");
                    Qt.quit();
                }
            ]);
        });
    }
    // the sample's import result stays under the header until it is closed (round 78, D587), and its × comes first in
    // the Tab order: closed first, as the person would, so Tab starts in the plan as it did
    function closeNotice(then) {
        var a = panel.card.activity;
        if (!a || !a.id) { then(); return; }
        panel.closeNotice(a.id);
        var deadline = Date.now() + 30000;
        function look() {
            var b = panel.card.activity;
            if (!b || b.text === "" || Date.now() > deadline) { rig.whenSettled(then); return; }
            rig.pause(100, look);
        }
        look();
    }
    // once the window is up and its first card read, however long a busy machine takes (D468)
    Component.onCompleted: rig.whenUp(function () {
        rig.closeNotice(rig.run);
    })
}
QML
sed -i "s|^    property string shot: \"SHOT\"$|    property string shot: \"$shot\"|" "$work/cfg/shell.qml"
# the window starts at WIDTH: a shown offscreen window ignores a later resize
sed -i "s/^        implicitWidth: 1100$/        implicitWidth: ${WIDTH:-760}/" "$work/cfg/plugin/qml/Panel.qml"
rig_waits "$work/cfg/shell.qml" "$work"
rig_watch "$work"
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 600 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
rig_unwatch
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "gear-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
