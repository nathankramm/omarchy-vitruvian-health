#!/usr/bin/env bash
# tools/add-bench.sh DATA [SHOT]: Add a document's two links with real clicks, offscreen (D186).
#
# Like tools/records-bench.sh (nothing installed, nothing on screen, a COPY of DATA). Opens Add a document,
# clicks "How to export Apple Health, Health Connect or WHOOP ›" and reads the steps it opens against the card's
# own rows, closes them, clicks "What Vitruvian reads ›", reads where Definitions opens, and clicks ‹ Back.
# Prints key=value lines. With SHOT it saves SHOT-links.png and SHOT-steps.png.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/add-bench.sh "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/add-bench.sh DATA [SHOT]" >&2; exit 2; }
data=$1 shot=$(realpath -m "${2:-/dev/null}")
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "add-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "add-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-add-XXXXXX)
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
    property string shot: "SHOT"
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "add", "units": "us"}))
    }
    function find(item, test) {
        if (!item) return null;
        if (test(item)) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i], test); if (f) return f; }
        return null;
    }
    function each(item, fn) {
        if (!item) return;
        fn(item);
        for (var i = 0; i < item.children.length; i++) rig.each(item.children[i], fn);
    }
    function named(name) { return rig.find(rig.win.contentItem, function (it) { return it.objectName === name; }); }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { t.destroy(); then(); }); t.start(); }
    function steps(list) {
        if (list.length === 0) return;
        var step = list[0];
        if (typeof step === "number") { rig.later(step, function () { rig.steps(list.slice(1)); }); return; }
        step();
        rig.later(500, function () { rig.steps(list.slice(1)); });
    }
    function click(item) { ev.mouseClick(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); }
    function snap(name) {
        if (rig.shot === "/dev/null") return;
        rig.win.contentItem.children[0].grabToImage(function (result) { rig.say("shot_" + name, result.saveToFile(rig.shot + "-" + name + ".png")); });
    }
    // every line under the steps' block, in order, as painted
    function painted() {
        var lines = [];
        rig.each(rig.named("export-steps"), function (it) {
            if (it.lineCount !== undefined && it.text !== undefined && it.text !== "" && it.visible) lines.push(it.text);
        });
        return lines;
    }
    function expected() {
        var lines = [];
        panel.card.onboarding.add_exports.forEach(function (e) {
            lines.push(e.title);
            e.steps.forEach(function (step, i) { lines.push((i + 1) + ". " + step); });
        });
        return lines;
    }
    function run() {
        var how = rig.named("add-export-steps"), reads = rig.named("add-what-reads");
        if (!how || !reads) { rig.say("error", "no links"); Qt.quit(); return; }
        rig.say("how_text", how.text);
        rig.say("how_name", how.Accessible.name);
        rig.say("reads_text", reads.text);
        rig.say("reads_name", reads.Accessible.name);
        rig.say("rest_steps_shown", rig.named("export-steps").visible);
        rig.snap("links");
        rig.steps([
            500,
            function () { rig.click(how); },
            function () {
                var lines = rig.painted();
                rig.say("open_steps_shown", rig.named("export-steps").visible);
                rig.say("open_text", how.text);
                rig.say("open_lines", lines.length);
                rig.say("open_titles", lines.filter(function (l) { return !/^\d/.test(l); }).join(" / "));
                rig.say("open_match_card", JSON.stringify(lines) === JSON.stringify(rig.expected()));
                rig.snap("steps");
            },
            function () { rig.click(how); },
            function () { rig.say("closed_steps_shown", rig.named("export-steps").visible); rig.click(reads); },
            1000,
            function () {
                var labs = rig.named("group-labs");
                rig.say("reference_view", panel.view);
                rig.say("labs_found", labs !== null);
                if (!labs) { Qt.quit(); return; }
                var view = labs;
                while (view && view.contentY === undefined) view = view.parent;
                // Labs' title right under ‹ Back, which stays fixed above the list (D187)
                var bar = rig.named("reference-back-bar");
                rig.say("labs_top", Math.round(labs.mapToItem(view, 0, 0).y - (bar ? bar.height : 0)));
            },
            function () { rig.click(rig.find(rig.win.contentItem, function (it) { return it.text === "‹ Back" && it.visible; })); },
            1000,
            function () {
                rig.say("back_view", panel.view);
                console.log("BENCH done");
                Qt.quit();
            }
        ]);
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
grep -q 'BENCH done' "$work/log" || { echo "add-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
