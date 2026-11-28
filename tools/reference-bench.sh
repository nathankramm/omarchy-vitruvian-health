#!/usr/bin/env bash
# tools/reference-bench.sh DATA: Definitions is findable (D149), offscreen.
#
# Like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). Opens the reference
# from the footer and measures it collapsed; then from Body clicks the waist's name with a real
# mouse click (QtTest's TestEvent), reads which entry is open and whether it is in view, and clicks
# ‹ Back; then the same from Health scrolled 60 px down, clicking a name in view, to show Back
# returns to the same place. Prints key=value lines: window_h, view_h, collapsed_h,
# open_from_footer, body_y, after_click_view, open_id, entry_in_view, back_view, back_y, health_y,
# health_clicked, health_open_id, health_back_view, health_back_y; footer_y (the footer link opens
# at the top, D152); then, Waist open, width and columns: the number of left edges the entries
# have (one column at every width, D152). With WIDTH the window starts that wide and only width and
# columns are measured.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample" --overflow
#     tools/reference-bench.sh "$tmp/sample"
#     tools/reference-bench.sh "$tmp/sample" 2400
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/reference-bench.sh DATA [WIDTH]" >&2; exit 2; }
data=$1 width=${2:-}
[[ $width =~ ^[0-9]*$ ]] || { echo "reference-bench: WIDTH is a number of pixels" >&2; exit 2; }
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "reference-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "reference-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-reference-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -r qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
cat >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import QtTest
import Quickshell
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var win: null
    // WIDTH given: only the columns step, at that width
    property bool only: false
    property real bodyY: 0
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "body", "units": "auto"}))
    }
    function find(item, test) {
        if (!item) return null;
        if (test(item)) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i], test); if (f) return f; }
        return null;
    }
    function view() { return find(rig.win.contentItem, function (it) { return it.clampY !== undefined; }); }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function click(item) { ev.mouseClick(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { t.destroy(); then(); }); t.start(); }
    // Health scrolled down: a lab's name in view, then Back to the same place
    function health() {
        panel.go("health");
        rig.later(500, function () {
            var h = rig.view();
            h.contentY = h.clampY(60);
            rig.say("health_y", Math.round(h.contentY));
            var name = rig.find(h, function (it) {
                if (it.objectName.indexOf("metric-") !== 0) return false;
                var y = it.mapToItem(h.contentItem, 0, 0).y;
                return y > h.contentY + 40 && y + it.height < h.contentY + h.height - 40;
            });
            // the view and its items are gone once the reference opens
            var clicked = name.objectName.slice("metric-".length);
            rig.click(name);
            rig.later(500, function () {
                var ref = rig.view();
                rig.say("health_clicked", clicked);
                rig.say("health_open_id", ref.openId);
                panel.closeReference();
                rig.later(500, function () {
                    rig.say("health_back_view", panel.view);
                    rig.say("health_back_y", Math.round(rig.view().contentY));
                    rig.columns();
                });
            });
        });
    }
    // Waist open: how many left edges the entries have, at the window's width (D152)
    function columns() {
        panel.openReference("waist");
        rig.later(700, function () {
            var ref = rig.view();
            var edges = {};
            var each = function (item) {
                if (item.objectName.indexOf("entry-") === 0) edges[Math.round(item.mapToItem(ref.contentItem, 0, 0).x)] = true;
                for (var i = 0; i < item.children.length; i++) each(item.children[i]);
            };
            each(ref.contentItem);
            rig.say("width", Math.round(rig.win.width));
            rig.say("columns", Object.keys(edges).length);
            console.log("BENCH done");
            Qt.quit();
        });
    }
    Timer {
        interval: 3500; running: true
        onTriggered: {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
            if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
            if (rig.only) { rig.columns(); return; }
            rig.say("window_h", rig.win.height);
            panel.openReference();
            rig.later(500, function () {
                var ref = rig.view();
                rig.say("view_h", Math.round(ref.height));
                rig.say("collapsed_h", Math.round(ref.contentHeight));
                rig.say("open_from_footer", ref.openId === "" ? "none" : ref.openId);
                rig.say("footer_y", Math.round(ref.contentY));
                panel.closeReference();
                rig.later(500, function () {
                    var body = rig.view();
                    body.contentY = body.clampY(40);
                    rig.bodyY = body.contentY;
                    rig.say("body_y", Math.round(rig.bodyY));
                    var name = rig.find(body, function (it) { return it.objectName === "metric-waist"; });
                    if (!name) { rig.say("error", "no waist name"); Qt.quit(); return; }
                    rig.click(name);
                    rig.later(500, function () {
                        var ref2 = rig.view();
                        rig.say("after_click_view", panel.view);
                        rig.say("open_id", ref2.openId);
                        var entry = ref2.entry(ref2.contentItem, ref2.openId);
                        var top = entry ? entry.mapToItem(ref2.contentItem, 0, 0).y : -1;
                        rig.say("entry_in_view", entry !== null && top >= ref2.contentY && top + entry.height <= ref2.contentY + ref2.height);
                        var back = rig.find(ref2, function (it) { return it.text === "‹ Back" && it.clicked !== undefined; });
                        rig.click(back);
                        rig.later(500, function () {
                            rig.say("back_view", panel.view);
                            rig.say("back_y", Math.round(rig.view().contentY));
                            rig.health();
                        });
                    });
                });
            });
        }
    }
}
QML
# the window starts at WIDTH: a shown offscreen window ignores a later resize
if [[ -n $width ]]; then
  sed -i "s/^        implicitWidth: 1100$/        implicitWidth: $width/" "$work/cfg/plugin/qml/Panel.qml"
  grep -q "implicitWidth: $width$" "$work/cfg/plugin/qml/Panel.qml" || { echo "reference-bench: Panel.qml has no implicitWidth: 1100" >&2; exit 1; }
  sed -i 's/^    property bool only: false$/    property bool only: true/' "$work/cfg/shell.qml"
fi
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 60 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "reference-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
