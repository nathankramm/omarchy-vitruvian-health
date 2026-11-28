#!/usr/bin/env bash
# tools/wrap-bench.sh VIEW DATA [WIDTH]: no line ends on a number whose unit starts the next (D183), and a
# number range keeps both ends together (D185).
#
# Like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). Opens VIEW in a window
# WIDTH px wide (default 760, Panel's minimumSize width), then lays each wrapped text out again in a
# TextEdit, which can say where a character sits. Prints key=value lines: width, texts (read),
# wrapped (over one line), pairs (a number and its unit inside a wrapped text), ranges (a number range
# inside one), split (those on two lines), and one `broken=` line per split.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample" --overflow
#     tools/wrap-bench.sh plan "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 2 || $# == 3 ]] || { echo "usage: tools/wrap-bench.sh VIEW DATA [WIDTH]" >&2; exit 2; }
view=$1 data=$2 width=${3:-760}
[[ $view =~ ^[a-z]+$ ]] || { echo "wrap-bench: VIEW is a window view" >&2; exit 2; }
[[ $width =~ ^[0-9]+$ ]] || { echo "wrap-bench: WIDTH is a number of pixels" >&2; exit 2; }
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "wrap-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "wrap-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-wrap-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -r qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
cat >"$work/cfg/shell.qml" <<QML
import QtQuick
import Quickshell
import "plugin/qml" as V
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    property var win: null
    property var pair: /\d[  ](?:lb|kg|g|mg|in|cm|m|min|s|h|bpm|mmHg|kcal|days?|reps?|mL|mmol)(?![A-Za-z])/g
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "$view", "units": "auto"}))
    }
    property var range: /\\d\u2013\u2060?\\d/g
    TextEdit {
        id: layout
        visible: false
        textFormat: TextEdit.PlainText
        wrapMode: TextEdit.WordWrap
    }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function each(item, fn) {
        if (!item) return;
        fn(item);
        for (var i = 0; i < item.children.length; i++) each(item.children[i], fn);
    }
    function seen(item) {
        for (var p = item; p; p = p.parent) if (!p.visible) return false;
        return true;
    }
    function pairsIn(t) {
        layout.width = t.width;
        layout.font = t.font;
        layout.text = t.text;
        var out = {"pairs": 0, "ranges": 0, "split": 0};
        var found;
        rig.pair.lastIndex = 0;
        while ((found = rig.pair.exec(t.text)) !== null) {
            out.pairs += 1;
            var number = layout.positionToRectangle(found.index).y;
            var unit = layout.positionToRectangle(found.index + 2).y;
            if (number !== unit) {
                out.split += 1;
                rig.say("broken", found[0] + " in: " + t.text);
            }
        }
        rig.range.lastIndex = 0;
        while ((found = rig.range.exec(t.text)) !== null) {
            out.ranges += 1;
            var low = layout.positionToRectangle(found.index).y;
            var high = layout.positionToRectangle(found.index + found[0].length - 1).y;
            if (low !== high) {
                out.split += 1;
                rig.say("broken", found[0] + " in: " + t.text);
            }
        }
        return out;
    }
    Timer {
        interval: 8000; running: true
        onTriggered: {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
            if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
            rig.say("width", Math.round(rig.win.width));
            var totals = {"texts": 0, "wrapped": 0, "pairs": 0, "ranges": 0, "split": 0};
            rig.each(rig.win.contentItem, function (t) {
                if (t.lineCount === undefined || t.text === undefined || t.text === "" || !rig.seen(t)) return;
                totals.texts += 1;
                if (t.lineCount < 2) return;
                totals.wrapped += 1;
                var got = rig.pairsIn(t);
                totals.pairs += got.pairs;
                totals.ranges += got.ranges;
                totals.split += got.split;
            });
            for (var key in totals) rig.say(key, totals[key]);
            console.log("BENCH done");
            Qt.quit();
        }
    }
}
QML
# the window starts at WIDTH: a shown offscreen window ignores a later resize
sed -i "s/^        implicitWidth: 1100$/        implicitWidth: $width/" "$work/cfg/plugin/qml/Panel.qml"
grep -q "implicitWidth: $width$" "$work/cfg/plugin/qml/Panel.qml" || { echo "wrap-bench: Panel.qml has no implicitWidth: 1100" >&2; exit 1; }
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 60 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "wrap-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
