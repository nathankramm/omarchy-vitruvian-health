#!/usr/bin/env bash
# tools/health-bench.sh DATA [WIDTH]: no Health row wraps (D165), offscreen.
#
# Like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). Opens Health in a
# window WIDTH px wide (default 760, Panel's minimumSize width), then reads every text in every
# table row and head ("health-row", "health-head"). Prints key=value lines: width, rows, heads,
# the widest text's line count per row kind, and one `wrapped=` line per text over one line.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample" --overflow
#     tools/health-bench.sh "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/health-bench.sh DATA [WIDTH]" >&2; exit 2; }
data=$1 width=${2:-760}
[[ $width =~ ^[0-9]+$ ]] || { echo "health-bench: WIDTH is a number of pixels" >&2; exit 2; }
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "health-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "health-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-health-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -r qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
cat >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import Quickshell
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var win: null
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "health", "units": "auto"}))
    }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function each(item, fn) {
        if (!item) return;
        fn(item);
        for (var i = 0; i < item.children.length; i++) each(item.children[i], fn);
    }
    Timer {
        interval: 3500; running: true
        onTriggered: {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
            if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
            rig.say("width", Math.round(rig.win.width));
            var counts = {"health-row": 0, "health-head": 0};
            var most = 1;
            rig.each(rig.win.contentItem, function (row) {
                if (!(row.objectName in counts) || !row.visible) return;
                counts[row.objectName] += 1;
                rig.each(row, function (t) {
                    if (t.lineCount === undefined || !t.visible || t.text === "") return;
                    most = Math.max(most, t.lineCount);
                    if (t.lineCount > 1) rig.say("wrapped", t.text);
                });
            });
            rig.say("rows", counts["health-row"]);
            rig.say("heads", counts["health-head"]);
            rig.say("most_lines", most);
            console.log("BENCH done");
            Qt.quit();
        }
    }
}
QML
# the window starts at WIDTH: a shown offscreen window ignores a later resize
sed -i "s/^        implicitWidth: 1100$/        implicitWidth: $width/" "$work/cfg/plugin/qml/Panel.qml"
grep -q "implicitWidth: $width$" "$work/cfg/plugin/qml/Panel.qml" || { echo "health-bench: Panel.qml has no implicitWidth: 1100" >&2; exit 1; }
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 60 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "health-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
