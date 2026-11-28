#!/usr/bin/env bash
# tools/plan-pdf-bench.sh DATA: Save plan as PDF with a real click, offscreen (D182).
#
# Like tools/link-bench.sh (nothing installed, nothing on screen, a COPY of DATA, and the fake browser, so
# nothing prints). Opens the Plan tab, scrolls to the link and clicks it. Prints key=value lines: whether
# the link shows, its name, what it says beside the button (round 18), the folder its link opens and whether
# the PDF is in it. With a real
# Chromium or Chrome and pdftotext it then prints the plan for real and adds what its lines did (D185):
# pages, range_splits, lone_words, bad_breaks (D199) and one `broken=` line for each.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/plan-pdf-bench.sh "$tmp/sample"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 ]] || { echo "usage: tools/plan-pdf-bench.sh DATA" >&2; exit 2; }
data=$1
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "plan-pdf-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -d $data ]] || { echo "plan-pdf-bench: no data folder $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-plan-pdf-XXXXXX)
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
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    property var win: null
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "plan", "units": "us"}))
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
        var link = rig.find(rig.win.contentItem, function (it) { return it.objectName === "plan-pdf"; });
        if (!link) { rig.say("error", "no link"); Qt.quit(); return; }
        rig.say("link_visible", link.visible);
        rig.say("link_text", link.text);
        if (!link.visible) { console.log("BENCH done"); Qt.quit(); return; }
        // found where the tab opens, beside Make a plan, with no scrolling (D187)
        rig.later(300, function () {
            var at = link.mapToItem(rig.win.contentItem, link.width / 2, link.height / 2);
            rig.say("in_view", at.y >= 0 && at.y <= rig.win.contentItem.height);
            ev.mouseClick(rig.win.contentItem, at.x, at.y, Qt.LeftButton, Qt.NoModifier, 10);
            rig.later(2500, function () {
                rig.say("notice", panel.notice);
                var r = rig.find(rig.win.contentItem, function (it) { return it.objectName === "plan-result"; });
                rig.say("result", r && r.visible ? r.children[0].text + (r.link !== "" ? " · " + r.link : "") : "");
                // on the button's line: the two share a middle
                rig.say("result_mid", r ? Math.round(r.mapToItem(rig.win.contentItem, 0, r.height / 2).y) : -1);
                rig.say("button_mid", Math.round(link.mapToItem(rig.win.contentItem, 0, link.height / 2).y));
                rig.say("notice_file", panel.result ? panel.result.file : "");
                console.log("BENCH done");
                Qt.quit();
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
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  VITRUVIAN_BROWSERS="$PWD/tests/fixtures/fake-browser" \
  timeout 60 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
# its link opens the folder the PDF is in (D187, round 18)
saved=$(grep -o 'BENCH notice_file=.*' "$work/log" | sed 's/^BENCH notice_file=//' || true)
[[ -n $saved ]] && { compgen -G "$saved/Vitruvian plan *.pdf" >/dev/null && echo "file_saved=true" || echo "file_saved=false"; }
grep -q 'BENCH done' "$work/log" || { echo "plan-pdf-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
# the real print, on a fresh copy: the fake browser's click left its own file in the first
command -v pdftotext >/dev/null || exit 0
cp -r "$data" "$work/print"
engine() { VITRUVIAN_HOME="$work/print" PYTHONDONTWRITEBYTECODE=1 "$PWD/bin/vitruvian" "$@"; }
printed=$(engine plan-pdf | python3 -I -c 'import json, sys; print(json.load(sys.stdin).get("pdf") or "")' || true)
[[ -n $printed ]] || exit 0
engine card | python3 -I -c 'import json, sys; json.dump(json.load(sys.stdin)["plan"], sys.stdout)' >"$work/plan.json"
python3 -B tools/plan_pdf_check.py "$printed" "$work/plan.json"
