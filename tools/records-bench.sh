#!/usr/bin/env bash
# tools/records-bench.sh DATA [SHOT.png]: Records' Remove asked in place, driven by real clicks and keys (D173), offscreen.
#
# Like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). Opens Records and,
# on the first document line: clicks Remove (the question shows in place; with SHOT, the window
# is saved there), still there at about 4.4 s and gone at about 6 s, clicks Remove and presses Esc
# (gone again at once), clicks Remove and Yes (the line reads Removed · Restore), then Restore
# (Remove is back). Prints key=value lines: proposal, ask_shown, ask_text, still_asking,
# after_timeout, after_esc, removed_shown, restore_shown, restored, then the entries appended:
# added_undo and added_restore.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/records-bench.sh "$tmp/sample" /tmp/records-remove.png
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/records-bench.sh DATA [SHOT.png]" >&2; exit 2; }
data=$1 shot=$(realpath -m "${2:-/dev/null}")
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "records-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -f $data/index.jsonl ]] || { echo "records-bench: no record in $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-records-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -r qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
before=$(wc -l <"$work/data/index.jsonl")
cat >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import QtTest
import Quickshell
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var win: null
    property string shot: "SHOT"
    property string pid: ""
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "records", "units": "us"}))
    }
    function find(item, test) {
        if (!item) return null;
        if (test(item)) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i], test); if (f) return f; }
        return null;
    }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { t.destroy(); then(); }); t.start(); }
    function line() { return rig.find(rig.win.contentItem, function (it) { return it.objectName === "records-line" && it.modelData && it.modelData.proposal === rig.pid; }); }
    function part(name) { return rig.find(rig.line(), function (it) { return it.objectName === name; }); }
    function shown(name) { var p = rig.part(name); return p !== null && p.visible; }
    function click(name) { var p = rig.part(name); ev.mouseClick(p, p.width / 2, p.height / 2, Qt.LeftButton, Qt.NoModifier, -1); }
    // polls every 100 ms, at most 5 s, then runs then()
    function until(test, then, tries) {
        tries = tries || 0;
        if (test() || tries > 50) { then(); return; }
        rig.later(100, function () { rig.until(test, then, tries + 1); });
    }
    function steps(list) {
        if (list.length === 0) return;
        var step = list[0];
        if (typeof step === "number") { rig.later(step, function () { rig.steps(list.slice(1)); }); return; }
        step();
        rig.later(600, function () { rig.steps(list.slice(1)); });
    }
    function asked() {
        rig.say("ask_shown", rig.shown("records-ask") && !rig.shown("records-remove"));
        var ask = rig.find(rig.part("records-ask"), function (it) { return it.text !== undefined && it.text.indexOf("Remove ") === 0; });
        rig.say("ask_text", ask ? ask.text : "");
    }
    function run() {
        var first = rig.find(rig.win.contentItem, function (it) { return it.objectName === "records-line" && it.visible && it.modelData && it.modelData.remove; });
        if (!first) { rig.say("error", "no document line"); Qt.quit(); return; }
        rig.pid = first.modelData.proposal;
        rig.say("proposal", rig.pid);
        rig.steps([
            function () { rig.click("records-remove"); },
            function () {
                rig.asked();
                if (rig.shot !== "/dev/null")
                    rig.win.contentItem.children[0].grabToImage(function (result) { rig.say("shot", result.saveToFile(rig.shot)); });
            },
            3200,
            function () { rig.say("still_asking", rig.shown("records-ask")); },
            1200,
            function () { rig.say("after_timeout", rig.shown("records-remove") && !rig.shown("records-ask")); rig.click("records-remove"); },
            function () { ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1); },
            function () { rig.say("after_esc", rig.shown("records-remove") && !rig.shown("records-ask")); rig.click("records-remove"); },
            function () { rig.click("records-yes"); },
            function () {
                rig.until(function () { return rig.line() !== null && rig.line().modelData.removed; }, function () {
                    rig.say("removed_shown", rig.shown("records-removed") && !rig.shown("records-remove"));
                    rig.say("restore_shown", rig.shown("records-restore"));
                    rig.click("records-restore");
                    rig.until(function () { return rig.line() !== null && !rig.line().modelData.removed; }, function () {
                        rig.say("restored", rig.shown("records-remove") && !rig.shown("records-removed"));
                        console.log("BENCH done");
                        Qt.quit();
                    });
                });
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
grep -q 'BENCH done' "$work/log" || { echo "records-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
tail -n +"$((before + 1))" "$work/data/index.jsonl" | /usr/bin/python3 -I -c '
import json, sys
added = [json.loads(line) for line in sys.stdin if line.strip()]
print("added_undo=%d" % sum(e.get("source") == "undo" for e in added))
print("added_restore=%d" % sum(e.get("source") == "restore" for e in added))
'
