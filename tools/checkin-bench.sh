#!/usr/bin/env bash
# tools/checkin-bench.sh DATA [fix|fitness|start|layout|failed]: the check-in driven by real keys (D152, D155–D157, D175), offscreen.
#
# Like tools/render.sh (nothing installed, nothing on screen, a COPY of DATA). Opens the
# check-in and drives it with real keys and clicks (QtTest's TestEvent): Tab skips Weight; a
# waist far from the last one asks to check it ("Last reading was ...") and Enter keeps it; on Neck, Shift+Tab in the
# empty first box steps back to Waist with its reading filled in, and Tab leaves it as it was; a
# click on Waist in the side list reopens it, that question runs again, the waist is corrected
# and Enter returns to Neck; Esc saves. Prints key=value lines: first_site, first_check,
# after_keep, prev_site, prev_text, tab_back, click_site, click_text, recheck, returned,
# returned_text, then the entries the save added: saved_count and one saved_<metric>=<value cm>
# per entry.
#
# fitness (D155, D173): opens Health and clicks "Start fitness tests"; 32 push-ups and 8 s one-leg stand
# with Enter, sit-to-stand left empty with Enter, which ends it. Prints link_view, fitness_sites,
# start_focus (the box with the keyboard), after_type,
# empty_site, end_view, then the saved entries.
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/checkin-bench.sh "$tmp/sample"
#
# start (D156): opens Body and clicks "Start check-in"; one digit typed at once lands in the first
# box. Prints start_view, start_site, start_focus, start_text.
#
# layout (D157): opens the check-in with "Start check-in" on Body; 199.8 and the first Down on
# Weight moves to Waist; 36.3 and Right at the text's end goes to Reading 2; 36.4, Left twice
# moves the cursor inside it, Right once more stays in it; Down saves Waist and goes to Neck;
# Down on empty Neck moves on to Shoulders, saving nothing; Up from Shoulders reopens Neck
# (empty, skipped) and Up again reopens Waist with both readings, keyboard in Reading 1; Esc
# saves. Prints first_down, right_box, mid_box, mid_text, after_waist, after_empty, up1, up2,
# up2_box, up2_text, then the saved entries.
#
# failed (D175): the fitness tests with the first two saves refused, as a full disk would. Esc on
# the second test stays there with its box filled; Enter on the last test stays on it, its box
# filled, and Enter again saves all three. Prints esc_view, esc_notice, esc_site, esc_text,
# last_view, last_notice, last_site, last_text, retry_view, retry_notice, then the saved entries.
#
# Each step reads the window once it settles, no engine run alive and no card due, and the record once every run has
# ended, however long a busy machine takes (D461; round 53, R53-1).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# == 1 || $# == 2 ]] || { echo "usage: tools/checkin-bench.sh DATA [fix|fitness|start|layout|failed]" >&2; exit 2; }
data=$1 scenario=${2:-fix}
[[ $scenario =~ ^(fix|fitness|start|layout|failed)$ ]] || { echo "checkin-bench: scenario is fix, fitness, start, layout or failed" >&2; exit 2; }
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "checkin-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -f $data/index.jsonl ]] || { echo "checkin-bench: no record in $data" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-checkin-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
cp -r "$data" "$work/data"
before=$(wc -l <"$work/data/index.jsonl")
# failed: a stand-in engine refuses the first two real saves; dry runs and the card go through
if [[ $scenario == failed ]]; then
  mv "$work/cfg/plugin/bin/vitruvian" "$work/cfg/plugin/bin/vitruvian-real"
  cat >"$work/cfg/plugin/bin/vitruvian" <<'SH'
#!/usr/bin/env bash
here=$(dirname "${BASH_SOURCE[0]}")
tally=$here/refused
# the verb's payload: its last argument, or, from the window, its environment (round 37, R24-E8)
payload=${!#}
[[ $payload == --args-env ]] && payload=${VITRUVIAN_ARGS//\\\"/\"}
if [[ " $* " == *" checkin-save "* && $payload != *'"dry_run":true'* && $(wc -c <"$tally" 2>/dev/null || echo 0) -lt 2 ]]; then
  printf x >>"$tally"
  echo '{"ok":false,"error":"no room","saved":[]}'
  exit 0
fi
exec "$here/vitruvian-real" "$@"
SH
  chmod +x "$work/cfg/plugin/bin/vitruvian"
fi
# every engine run the window starts, a check or a save that outlives the window, goes through the copy's bin/vitruvian:
# it notes its own process id in runs.log, so the rig and the bench can tell which are still running (D461, R53-1)
mv "$work/cfg/plugin/bin/vitruvian" "$work/cfg/plugin/bin/vitruvian-engine"
printf '#!/usr/bin/env bash\necho "$$" >>%q\nexec /usr/bin/bash "$(dirname "${BASH_SOURCE[0]}")/vitruvian-engine" "$@"\n' \
  "$work/runs.log" >"$work/cfg/plugin/bin/vitruvian"
chmod +x "$work/cfg/plugin/bin/vitruvian"
: >"$work/runs.log"
cat >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import QtTest
import Quickshell
import "plugin/qml" as V

ShellRoot {
    id: rig
    property var win: null
    property string scenario: "fix"
    property string work: "@WORK@"
    property var memo: ({})
    TestEvent { id: ev }
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": rig.scenario === "fitness" ? "health" : (rig.scenario === "failed" ? "fitness" : (rig.scenario === "start" || rig.scenario === "layout" ? "body" : "checkin")), "units": "us"}))
    }
    function find(item, test) {
        if (!item) return null;
        if (test(item)) return item;
        for (var i = 0; i < item.children.length; i++) { var f = find(item.children[i], test); if (f) return f; }
        return null;
    }
    function view() { return find(rig.win.contentItem, function (it) { return it.sites !== undefined && it.reopen !== undefined; }); }
    function say(key, value) { console.log("BENCH " + key + "=" + value); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { t.destroy(); then(); }); t.start(); }
    function key(k, mods) { ev.keyClick(k, mods || Qt.NoModifier, -1); }
    function type(text) { for (var i = 0; i < text.length; i++) ev.keyClickChar(text[i], Qt.NoModifier, -1); }
    function site() { var v = rig.view(); return v.site ? v.site.id : "none"; }
    function first() { var f = rig.view().field(0); return f ? f.text : ""; }
    // the box that has the keyboard, by slot; -1 for none
    function focused() { var v = rig.view(); for (var i = 0; i < 3; i++) { var f = v.field(i); if (f && f.typing) return i; } return -1; }
    function text(i) { var f = rig.view().field(i); return f ? f.text : ""; }
    // the check-in's button with the keyboard, by its objectName; "none" when it is not on one
    function button() {
        var b = rig.find(rig.view(), function (it) { return it.activeFocus && it.objectName.indexOf("checkin-") === 0; });
        return b ? b.objectName : "none";
    }
    // what the window says about the save: the check-in's own line above its buttons, or the line beside
    // the button that starts the next one (round 18), else the notice line under the header
    function notice() {
        var c = rig.find(rig.win.contentItem, function (it) { return it.sites !== undefined && it.reopen !== undefined; });
        if (c && c.message !== "") return c.message;
        if (panel.result !== null) return panel.result.text;
        var n = rig.find(rig.win.contentItem, function (it) { return it.objectName === "notice"; });
        return n && n.parent.visible ? n.text : "";
    }
    function failed() {
        rig.until(function () { return rig.view() !== null && rig.view().site !== null; }, function () {
            rig.steps([
                function () { rig.type("32"); rig.key(Qt.Key_Return); },
                function () { rig.type("8"); rig.key(Qt.Key_Escape); },
                function () {
                    rig.say("esc_view", panel.view); rig.say("esc_notice", rig.notice()); rig.say("esc_site", rig.site());
                    rig.say("esc_text", rig.text(0)); rig.key(Qt.Key_Return);
                },
                function () { rig.type("9"); rig.key(Qt.Key_Return); },
                function () {
                    rig.say("last_view", panel.view); rig.say("last_notice", rig.notice()); rig.say("last_site", rig.site());
                    rig.say("last_text", rig.text(0)); rig.key(Qt.Key_Return);
                },
                function () {
                    rig.until(function () { return panel.view !== "checkin"; }, function () {
                        rig.say("retry_view", panel.view); rig.say("retry_notice", "[" + rig.notice() + "]");
                        console.log("BENCH done"); Qt.quit();
                    });
                }
            ]);
        });
    }
    function start() {
        var button = rig.find(rig.win.contentItem, function (it) { return it.objectName === "start-checkin"; });
        if (!button) { rig.say("error", "no start button"); Qt.quit(); return; }
        ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        rig.until(function () { return panel.view === "checkin" && rig.view() !== null && rig.view().site !== null; }, function () {
            rig.say("start_view", panel.view);
            rig.say("start_site", rig.site());
            rig.say("start_focus", rig.focused());
            rig.type("1");
            rig.say("start_text", "[" + rig.text(0) + "]");
            console.log("BENCH done");
            Qt.quit();
        });
    }
    function layout() {
        var button = rig.find(rig.win.contentItem, function (it) { return it.objectName === "start-checkin"; });
        if (!button) { rig.say("error", "no start button"); Qt.quit(); return; }
        ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        rig.until(function () { return panel.view === "checkin" && rig.view() !== null && rig.view().site !== null; }, function () {
            rig.steps([
                function () { rig.type("199.8"); rig.key(Qt.Key_Down); },
                function () { rig.say("first_down", rig.site()); rig.type("36.3"); rig.key(Qt.Key_Right); },
                function () { rig.say("right_box", rig.focused()); rig.type("36.4"); rig.key(Qt.Key_Left); rig.key(Qt.Key_Left); rig.key(Qt.Key_Right); },
                function () { rig.say("mid_box", rig.focused()); rig.type("9"); rig.say("mid_text", rig.text(1)); rig.key(Qt.Key_Backspace); rig.key(Qt.Key_Down); },
                function () { rig.say("after_waist", rig.site()); rig.key(Qt.Key_Down); },
                function () { rig.say("after_empty", rig.site()); rig.key(Qt.Key_Up); },
                function () { rig.say("up1", rig.site()); rig.key(Qt.Key_Up); },
                function () {
                    rig.say("up2", rig.site()); rig.say("up2_box", rig.focused());
                    rig.say("up2_text", rig.text(0) + "," + rig.text(1));
                    rig.key(Qt.Key_Escape);
                },
                function () { console.log("BENCH done"); Qt.quit(); }
            ]);
        });
    }
    function fitness() {
        var link = rig.find(rig.win.contentItem, function (it) { return it.objectName === "start-fitness"; });
        if (!link) { rig.say("error", "no Start fitness tests"); Qt.quit(); return; }
        ev.mouseClick(link, link.width / 2, link.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        rig.until(function () { return panel.view === "checkin"; }, rig.fitnessSteps);
    }
    // polls every 100 ms until test() holds, 2 minutes at the most on the clock, never a count of polls, which a busy
    // machine stretches (D461), then runs then()
    function until(test, then, deadline) {
        deadline = deadline || Date.now() + 120000;
        if (test() || Date.now() > deadline) { then(); return; }
        rig.later(100, function () { rig.until(test, then, deadline); });
    }
    // the engine runs still going: each run notes its process id in runs.log, and the bench's watcher writes how many
    // of the lines it has read are runs still alive (live: "<lines read> <alive>"); a run newer than its last look
    // counts as alive
    function reader(path) { return Qt.createQmlObject('import Quickshell.Io; FileView { blockLoading: true; path: "' + path + '" }', rig); }
    function liveRuns() {
        if (!rig.memo.runsLog) { rig.memo.runsLog = rig.reader(rig.work + "/runs.log"); rig.memo.live = rig.reader(rig.work + "/live"); }
        rig.memo.runsLog.reload(); rig.memo.runsLog.waitForJob();
        rig.memo.live.reload(); rig.memo.live.waitForJob();
        var lines = rig.memo.runsLog.text().split("\n").filter(function (l) { return /^[0-9]+$/.test(l); }).length;
        var seen = rig.memo.live.text().split(" ");
        var read = Number(seen[0]), alive = Number(seen[1]);
        return isNaN(read) || isNaN(alive) ? 1 : alive + Math.max(0, lines - read);
    }
    function engines() { var o = []; for (var i = 0; i < panel.data.length; i++) { var d = panel.data[i]; if (d && d.busy !== undefined && d.refresh !== undefined) o.push(d); } return o; }
    // nothing in flight: no engine run and no card due, twice in a row, so a file a save just wrote has its card started
    function settled() { return !rig.engines().some(function (e) { return e.busy; }) && rig.liveRuns() === 0; }
    function whenSettled(then) {
        var held = 0;
        rig.until(function () { held = rig.settled() ? held + 1 : 0; return held >= 2; }, then);
    }
    function fitnessSteps() {
        rig.steps([
            function () {
                rig.say("link_view", panel.view);
                rig.say("fitness_sites", rig.view().sites.map(function (s) { return s.id; }).join(","));
                rig.say("start_focus", rig.focused());
                rig.type("32"); rig.say("after_type", "[" + rig.text(0) + "]"); rig.key(Qt.Key_Return);
            },
            function () { rig.type("8"); rig.key(Qt.Key_Return); },
            function () { rig.say("empty_site", rig.site()); rig.key(Qt.Key_Return); },
            function () { rig.say("end_view", panel.view); console.log("BENCH done"); Qt.quit(); }
        ]);
    }
    // each step, then 600 ms, then until the window settles: a key's check or save ends before the next step reads
    // what it did, however long a busy machine takes (round 53, R53-1; D461)
    function steps(list) {
        if (list.length === 0) return;
        list[0]();
        rig.later(600, function () { rig.whenSettled(function () { rig.steps(list.slice(1)); }); });
    }
    function findWindow() {
        for (var i = 0; i < panel.data.length; i++)
            if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
        return rig.win !== null;
    }
    // the bench starts once the window is up and the engine has read its first card: 3.5 s at the least, as before
    // round 53, 2 minutes at the most
    Timer {
        interval: 3500; running: true
        onTriggered: rig.until(function () { return rig.findWindow() && rig.settled(); }, rig.begin)
    }
    function begin() {
        if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
        if (rig.scenario === "fitness") { rig.fitness(); return; }
        if (rig.scenario === "start") { rig.start(); return; }
        if (rig.scenario === "layout") { rig.layout(); return; }
        if (rig.scenario === "failed") { rig.failed(); return; }
        rig.say("first_site", rig.site());
        rig.steps([
            function () { rig.key(Qt.Key_Tab); },
            function () { rig.type("40"); rig.key(Qt.Key_Return); },
            function () { rig.say("first_check", rig.view().message.indexOf("Last reading was") === 0); rig.key(Qt.Key_Return); },
            function () { rig.say("after_keep", rig.site()); rig.key(Qt.Key_Backtab, Qt.ShiftModifier); },
            function () { rig.say("prev_site", rig.site()); rig.say("prev_text", rig.first()); rig.key(Qt.Key_Tab); },
            function () {
                rig.say("tab_back", rig.site());
                var w = rig.find(rig.view(), function (it) { return it.objectName === "site-waist"; });
                ev.mouseClick(w, w.width / 2, w.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
            },
            // round 25: looked at, a site keeps its confirmation; entered again, the rules run again
            function () {
                rig.say("click_site", rig.site());
                rig.say("click_text", rig.first());
                rig.key(Qt.Key_A, Qt.ControlModifier);
                rig.type("41");
                rig.key(Qt.Key_Return);
            },
            function () {
                rig.say("recheck", rig.view().message.indexOf("Last reading was") === 0);
                rig.key(Qt.Key_A, Qt.ControlModifier);
                rig.type("36.0");
                rig.key(Qt.Key_Return);
            },
            function () { rig.say("returned", rig.site()); rig.say("returned_text", "[" + rig.first() + "]"); rig.key(Qt.Key_Escape); },
            function () { console.log("BENCH done"); Qt.quit(); }
        ]);
    }
}
QML
sed -i "s/^    property string scenario: \"fix\"$/    property string scenario: \"$scenario\"/; s|@WORK@|$work|" "$work/cfg/shell.qml"
grep -q "property string scenario: \"$scenario\"" "$work/cfg/shell.qml" || { echo "checkin-bench: scenario not set" >&2; exit 1; }
# the watcher: every 50 ms, how many of runs.log's lines it read and how many of those runs are alive (in /proc and no
# zombie), for the rig's settled(); it ends with the bench
printf '0 0\n' >"$work/live"
(
  while [[ -f $work/live ]]; do
    mapfile -t pids <"$work/runs.log"
    alive=0
    for pid in "${pids[@]}"; do
      [[ -e /proc/$pid && $(cut -d' ' -f3 "/proc/$pid/stat" 2>/dev/null) != Z ]] && alive=$((alive + 1))
    done
    printf '%s %s\n' "${#pids[@]}" "$alive" >"$work/live.next" && mv -f "$work/live.next" "$work/live"
    sleep 0.05
  done
) &
watcher=$!
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 600 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
kill "$watcher" 2>/dev/null || true
wait "$watcher" 2>/dev/null || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
grep -q 'BENCH done' "$work/log" || { echo "checkin-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
# a save that outlives the window may still be writing: the record is read once every run the bench started has ended
for pid in $(sort -u "$work/runs.log"); do
  for _ in $(seq 1200); do
    [[ -e /proc/$pid && $(cut -d' ' -f3 "/proc/$pid/stat" 2>/dev/null) != Z ]] || break
    sleep 0.1
  done
done
tail -n +"$((before + 1))" "$work/data/index.jsonl" | /usr/bin/python3 -I -c '
import json, sys
added = [json.loads(line) for line in sys.stdin if line.strip()]
print("saved_count=%d" % len(added))
for e in added:
    print("saved_%s=%s" % (e["metric"], e["value"]))
'
