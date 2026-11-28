#!/usr/bin/env bash
# tools/link-bench.sh DATA [SHOT.png]: a link under a real pointer, offscreen (D180).
#
# Like tools/records-bench.sh (nothing installed, nothing on screen, a COPY of DATA). Opens Body and
# moves the pointer onto the height in its footnote and onto a metric's name. Prints key=value lines:
# the link it found, the color at rest and under the pointer, the accent, and the cursor shape.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/link-bench.sh "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/link-bench.sh DATA [SHOT.png]" >&2; exit 2; }
data=$1 shot=$(realpath -m "${2:-/dev/null}")
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "link-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "link-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-link-XXXXXX)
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
import qs.Commons as Commons
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var win: null
    property string shot: "SHOT"
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "body", "units": "us"}))
    }
    function find(item, test) {
        if (!item) return null;
        if (test(item)) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i], test); if (f) return f; }
        return null;
    }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(then); t.start(); }
    function run() {
        var line = rig.find(rig.win.contentItem, function (it) { return it.objectName === "definition"; });
        if (!line) { rig.say("error", "no footnote"); Qt.quit(); return; }
        var x = -1;
        for (var i = 0; i < line.width; i += 2) if (line.linkAt(i, 6) !== "") { x = i + 3; break; }
        rig.say("link_at_rest", line.hoveredLink === "");
        rig.say("rest_tint", line.tint);
        rig.say("rest_opacity", line.opacity);
        rig.say("accent", Commons.Color.accent);
        rig.say("rich_text", line.textFormat === Text.RichText);
        rig.say("name", line.Accessible.name);
        if (x < 0) { rig.say("error", "no link in the footnote"); Qt.quit(); return; }
        var spot = line.mapToItem(rig.win.contentItem, x, 6);
        ev.mouseMove(rig.win.contentItem, spot.x, spot.y, 10, Qt.NoButton, Qt.NoModifier);
        rig.later(500, function () {
            rig.say("hover_link", line.hoveredLink);
            rig.say("hover_tint", line.tint);
            rig.say("hover_opacity", line.opacity);
            rig.say("hover_markup_accent", line.text.indexOf(String(Commons.Color.accent)) >= 0);
            var link = rig.find(rig.win.contentItem, function (it) { return it.hovered !== undefined && it.text !== undefined && it.visible && it.text.indexOf("Waist") === 0; });
            if (!link) { rig.say("error", "no metric link"); Qt.quit(); return; }
            rig.say("vlink_rest", link.color);
            var at = link.mapToItem(rig.win.contentItem, link.width / 2, link.height / 2);
            ev.mouseMove(rig.win.contentItem, at.x, at.y, 10, Qt.NoButton, Qt.NoModifier);
            rig.later(500, function () {
                rig.say("vlink_hover", link.color);
                rig.say("vlink_underlined", link.font.underline);
                if (rig.shot === "/dev/null") { console.log("BENCH done"); Qt.quit(); return; }
                rig.win.contentItem.children[0].grabToImage(function (result) {
                    rig.say("shot", result.saveToFile(rig.shot));
                    console.log("BENCH done");
                    Qt.quit();
                });
            });
        });
    }
    Timer {
        interval: 3500; running: true
        onTriggered: {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
            if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
            rig.run();
        }
    }
}
QML
sed -i "s|^    property string shot: \"SHOT\"$|    property string shot: \"$shot\"|" "$work/cfg/shell.qml"
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 60 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "link-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
