#!/usr/bin/env bash
# tools/journey-bench.sh DATA VIEW JOURNEY.js [WIDTH [HEIGHT]]: one journey through the real window, offscreen,
# with real clicks and keys (the seamless audit's journeys, D187).
#
# Like tools/render.sh: nothing installed, nothing on screen, a COPY of DATA ("-" for an empty record). The
# window opens at VIEW ("" for the card's own start) and WIDTH × HEIGHT (1100 × 760 by default; QT_SCALE_FACTOR
# passes through, as a system scale), then runs JOURNEY.js: the body
# of a JavaScript array of steps, as round 12's rig took them. A number waits that many ms, then until the window is
# settled: no engine run of its own in flight, the card's or a verb's, a save that outlives the window included, and no
# card due on a timer (round 52: a fixed wait passed on a quiet machine and failed on a busy one); {ms: n} waits n ms
# and no more, for a journey that acts while a run goes on. A function runs; {wait: "text"} and {gone: "text"} wait for
# painted text; {until: fn} waits for a test; each wait gives up after {timeout: ms}, 2 minutes by default (and says
# miss=), and the whole journey after JOURNEY_TIMEOUT seconds, 10 minutes by default. rig.layout() measures the
# loaded view against the layout rules (tools/journey-layout.js, round 18). The rig's helpers:
# click(text), clickItem(item), doubleClick(item), byText(text), byName(objectName), allNamed(objectName), key(k, mods), type(s),
# enter(), tab(), esc(), say(key, value), view() (the loaded view), ci() (the check-in), hide() and show() (the
# window closed and opened again), tabs() (the tab buttons painted), shot(path) (the window as a PNG), data() (the
# record's folder, the copy), verbs(name) (how many engine runs of that verb the window started), run(argv) (a short process, waited for as an engine run is), spawn(argv) (a process that
# stays: a stand-in for the agent a click opened, tests/standin_agent.py, since the bench never launches one), rig.repo
# (this repo) and rig.memo (an object a journey keeps values in).
#
# xdg-open, wl-copy, omarchy-agent, omarchy-menu and omarchy-shell are stand-ins that only log their arguments: the bench prints them as
# opened=<args>. THEME=light paints the light fixture theme. VITRUVIAN_TODAY passes through, and so does VITRUVIAN_AGENT_FILE, Claude by default
# (tests/fixtures/agent-claude). Prints key=value lines, then, once every engine run the journey started has ended,
# saved_count and one saved_<metric>=<value> per entry the journey added to the record.
set -euo pipefail
[[ $# -ge 3 && $# -le 5 ]] || { echo "usage: tools/journey-bench.sh DATA VIEW JOURNEY.js [WIDTH [HEIGHT]]" >&2; exit 2; }
theme=${THEME:-dark}
[[ $theme == dark || $theme == light ]] || { echo "journey-bench: THEME is dark or light" >&2; exit 2; }
data=$1 view=$2 journey=$(realpath -- "$3") width=${4:-1100} height=${5:-760}
[[ $data == - ]] || data=$(realpath -- "$data")
cd "$(dirname "${BASH_SOURCE[0]}")/.."
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "journey-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ -f $journey ]] || { echo "journey-bench: no journey $journey" >&2; exit 1; }
[[ $data == - || -d $data ]] || { echo "journey-bench: no folder $data" >&2; exit 1; }
[[ $view =~ ^[a-z]*$ && $width =~ ^[0-9]+$ && $height =~ ^[0-9]+$ ]] || { echo "journey-bench: VIEW is a word, WIDTH and HEIGHT numbers" >&2; exit 2; }
work=$(mktemp -d -t vitruvian-journey-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap '[[ -n ${KEEP_WORK:-} ]] && { cp "$work/log" "$KEEP_WORK"; cp -a "$work/data" "$KEEP_WORK.data"; }; rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin" "$work/bin" "$work/home/.local/state/omarchy/current/theme"
# a theme whose accent is its own color, as every Omarchy theme's is: with none, the shell paints the accent in the
# text's color, and no rule can tell a link from a line (round 20); THEME=light paints the light one (round 70)
cp "tests/fixtures/theme-$theme/colors.toml" "$work/home/.local/state/omarchy/current/theme/"
# TEXT_SIZE sets the shell's own text size, [font] base-size, as a person sets it (round 38, M24: 16 px)
[[ -n ${TEXT_SIZE:-} ]] && { mkdir -p "$work/home/.config/omarchy"; printf "[font]\nbase-size = %s\n" "$TEXT_SIZE" >"$work/home/.config/omarchy/shell.toml"; }
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
# every engine run the window starts, a card, a verb or a save that outlives the window, goes through the copy's
# bin/vitruvian: it notes its own process id in runs.log, so the rig and the bench can tell which are still running,
# and its verb in verbs.log, the word after the window's --units and --data, so a journey can count what a click sent
mv "$work/cfg/plugin/bin/vitruvian" "$work/cfg/plugin/bin/vitruvian-engine"
printf '#!/usr/bin/env bash\necho "$$" >>%q\nv=("$@")\nwhile [[ ${v[0]:-} == --units || ${v[0]:-} == --data ]]; do v=("${v[@]:2}"); done\necho "${v[0]:-}" >>%q\nexec /usr/bin/bash "$(dirname "${BASH_SOURCE[0]}")/vitruvian-engine" "$@"\n' \
  "$work/runs.log" "$work/verbs.log" >"$work/cfg/plugin/bin/vitruvian"
chmod +x "$work/cfg/plugin/bin/vitruvian"
: >"$work/runs.log"
: >"$work/verbs.log"
sed -i "s/^        implicitWidth: 1100$/        implicitWidth: $width/; s/^        readonly property int askedHeight: 760$/        readonly property int askedHeight: $height/" "$work/cfg/plugin/qml/Panel.qml"
grep -q "askedHeight: $height$" "$work/cfg/plugin/qml/Panel.qml" || { echo "journey-bench: Panel.qml has no askedHeight: 760" >&2; exit 1; }
# -a keeps the files' times: a job's age is its file's mtime
if [[ $data == - ]]; then mkdir -p "$work/data"; else cp -a "$data" "$work/data"; fi
before=0
[[ -f $work/data/index.jsonl ]] && before=$(wc -l <"$work/data/index.jsonl")
for stub in xdg-open wl-copy omarchy-agent omarchy-menu omarchy-shell; do
  printf '#!/usr/bin/env bash\necho "%s $*" >>"%s/opened"\ncat >/dev/null 2>&1 || true\n' "$stub" "$work" >"$work/bin/$stub"
  chmod +x "$work/bin/$stub"
done
{
  sed "s|@VIEW@|$view|; s|@REPO@|$PWD|; s|@WORK@|$work|" <<'QML'
import QtQuick
import QtTest
import Quickshell
import qs.Commons as Theme
import "plugin/qml" as V
// Plan loads SetupForm from its own folder: the import makes that folder known (tools/render.sh)
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    property var win: null
    property string repo: "@REPO@"
    property string work: "@WORK@"
    property var memo: ({})
    property var procs: []
    TestEvent { id: ev }
    // the panel as Omarchy's shell.qml mounts a panel plugin (round 36, H1): in a Loader active only while it is open.
    // hide() asks the shell, which calls the panel's close() and unloads it; show() loads it again and opens it. A rig
    // that kept the panel alive hid a close that saved nothing on a real install (round 35, F-1)
    property var panel: loader.item
    property bool panelOpen: true
    property var fakeShell: QtObject {
        function hide(id) {
            rig.say("shell_hide", id);
            if (loader.item && typeof loader.item.close === "function")
                loader.item.close();
            rig.panelOpen = false;
            return true;
        }
    }
    Loader {
        id: loader
        source: "plugin/qml/Panel.qml"
        active: rig.panelOpen
        asynchronous: true
        onItemChanged: if (!item) rig.win = null
        onLoaded: {
            item.shell = rig.fakeShell;
            item.open(JSON.stringify(rig.started ? {"units": "us"} : {"view": "@VIEW@", "units": "us"}));
            rig.started = true;
            rig.findWindow();
        }
    }
    property bool started: false
    function say(k, v) { console.log("BENCH " + k + "=" + String(v).replace(/\n/g, " / ")); }
    function later(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { t.destroy(); then(); }); t.start(); }
    function each(item, fn) { if (!item) return; fn(item); for (var i = 0; i < item.children.length; i++) rig.each(item.children[i], fn); }
    function shownChain(it) { for (var p = it; p && p !== rig.win.contentItem; p = p.parent) { if (!p.visible || p.opacity === 0) return false; } return true; }
    function plain(t) { return t.replace(/ /g, " ").replace(/⁠/g, ""); }
    function byText(t, exact) {
        var hit = null;
        rig.each(rig.top(), function (it) {
            // a notice is one text, as a person reads it: its bold first sentence and the rest are its parts (round 78)
            if (hit || typeof it.text !== "string" || !it.text || it.font === undefined || it.noticePart === true) return;
            var p = rig.plain(it.text);
            if ((exact ? p === t : p.indexOf(t) >= 0) && rig.shownChain(it)) hit = it;
        });
        return hit;
    }
    function byName(n) { var hit = null; rig.each(rig.top(), function (it) { if (!hit && it.objectName === n && rig.shownChain(it)) hit = it; }); return hit; }
    // a notice's ×, by the notice's own name (qml/VNotice.qml)
    function closeOf(n) { var box = rig.byName(n); if (!box) return null; for (var i = 0; i < box.children.length; i++) if (box.children[i].objectName === "notice-close") return box.children[i]; return null; }
    function allNamed(n) { var o = []; rig.each(rig.top(), function (it) { if (it.objectName === n && rig.shownChain(it)) o.push(it); }); return o; }
    // every painted text, in reading order, joined: what a person sees
    function texts() {
        var o = [];
        rig.each(rig.top(), function (it) {
            if (typeof it.text !== "string" || !it.text || it.font === undefined || it.noticePart === true || !rig.shownChain(it) || it.toString().indexOf("TextInput") >= 0) return;
            var at = it.mapToItem(rig.win.contentItem, 0, 0);
            o.push({ y: Math.round(at.y), x: Math.round(at.x), t: rig.plain(it.text) });
        });
        o.sort(function (a, b) { return a.y - b.y || a.x - b.x; });
        return o.map(function (e) { return e.t; }).join(" | ");
    }
    function view() { return panel && panel.data.length ? rig.find(function (it) { return it.host !== undefined && it.contentY !== undefined; }) : null; }
    function find(test) { var hit = null; rig.each(rig.top(), function (it) { if (!hit && test(it)) hit = it; }); return hit; }
    function ci() { return rig.find(function (it) { return it.sites !== undefined && it.reopen !== undefined; }); }
    function scroller() { return rig.find(function (it) { return it.notchStep !== undefined && rig.shownChain(it); }); }
    function bring(item) { var s = rig.scroller(); if (s && item) { for (var p = item; p; p = p.parent) if (p === s) { s.bringIntoView(item); break; } } }
    function clickItem(item) { rig.bring(item); ev.mouseClick(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); }
    // press, release, press again as a double-click, release: the fastest two clicks a person makes
    function doubleClick(item) { rig.bring(item); ev.mouseDoubleClickSequence(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); }
    function click(t, exact) { var it = rig.byText(t, exact); if (!it) { rig.say("miss", "click " + t); return; } rig.clickItem(it); }
    // the tab buttons painted in the header, by label
    function tabs() {
        var o = [];
        ["Body", "Health", "Plan", "Records", "Review"].forEach(function (t) { if (rig.byText(t, true) && rig.byText(t, true).parent.selected !== undefined) o.push(t); });
        return o.join(",");
    }
    function key(k, mods) { ev.keyClick(k, mods || Qt.NoModifier, -1); }
    function type(s) { for (var i = 0; i < s.length; i++) ev.keyClickChar(s[i], Qt.NoModifier, -1); }
    function enter() { rig.key(Qt.Key_Return); }
    function tab() { rig.key(Qt.Key_Tab); }
    function esc() { rig.key(Qt.Key_Escape); }
    function shot(path) {
        var ok = rig.win.contentItem.children[0].grabToImage(function (r) { rig.say("shot", r.saveToFile(path) ? path : "failed " + path); });
        if (!ok) rig.say("shot", "failed " + path);
    }
    function data() { return panel && panel.card ? panel.card.folder : rig.folder; }
    property string folder: ""
    function spawn(argv) { var p = Qt.createQmlObject("import Quickshell.Io; Process {}", rig); p.command = argv; p.running = true; return p; }
    function run(argv) { rig.procs.push(rig.spawn(argv)); }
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
    function verbs(name) {
        if (!rig.memo.verbsLog) rig.memo.verbsLog = rig.reader(rig.work + "/verbs.log");
        rig.memo.verbsLog.reload(); rig.memo.verbsLog.waitForJob();
        return rig.memo.verbsLog.text().split("\n").filter(function (l) { return l === name; }).length;
    }
    function engines() { var o = []; if (panel) for (var i = 0; i < panel.data.length; i++) { var d = panel.data[i]; if (d && d.busy !== undefined && d.refresh !== undefined) o.push(d); } return o; }
    // nothing in flight: the window loaded, no engine run, no card due, no process a journey started
    function settled() {
        if (loader.status === Loader.Loading) return false;
        if (rig.engines().some(function (e) { return e.busy; })) return false;
        if (rig.procs.some(function (p) { return p.running; })) return false;
        return rig.liveRuns() === 0;
    }
    function hide() { panel.requestClose(); }
    // as a summon does: the Loader is active again, and the fresh panel opens
    function show() { if (rig.panelOpen && panel) panel.open(JSON.stringify({"units": "us"})); else rig.panelOpen = true; }
    // the window's own close (Super W, the compositor), as round 35's second journey did it
    function closeWindow() { rig.win.visible = false; }
    // the window's content, or null while the panel is unloaded
    function top() { return rig.win && panel ? rig.win.contentItem : null; }
    function findWindow() {
        rig.win = null;
        if (!panel) return;
        for (var i = 0; i < panel.data.length; i++) if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
        if (panel.card) rig.folder = panel.card.folder;
    }
    function steps(list) {
        if (list.length === 0) { console.log("BENCH done"); Qt.quit(); return; }
        var s = list[0]; var rest = list.slice(1);
        if (typeof s === "number") { rig.later(s, function () { rig.steps([{ until: rig.settled, quiet: 2 }].concat(rest)); }); return; }
        if (typeof s === "function") { try { s(); } catch (e) { rig.say("miss", "step threw " + e); } rig.later(400, function () { rig.steps(rest); }); return; }
        if (s.ms !== undefined) { rig.later(s.ms, function () { rig.steps(rest); }); return; }
        var test = s.until ? s.until : (s.wait ? function () { return rig.byText(s.wait) !== null; } : function () { return rig.byText(s.gone) === null; });
        // a deadline on the clock, never a count of polls, which a busy machine stretches; `quiet` polls in a row, so a
        // file a save just wrote has its card started before the window counts as settled
        var deadline = Date.now() + (s.timeout || 120000), held = 0;
        function poll() {
            held = test() ? held + 1 : 0;
            if (held >= (s.quiet || 1)) { rig.later(200, function () { rig.steps(rest); }); return; }
            if (Date.now() > deadline) { rig.say("miss", "wait " + (s.wait || s.gone || (s.until === rig.settled ? "settled" : "until"))); rig.steps(rest); return; }
            rig.later(100, poll);
        }
        poll();
    }
    // the journey starts once the window is up and the engine has read its first card, however long a busy machine
    // takes: 2.5 s at the least, as before round 52, 2 minutes at the most
    function start() {
        var deadline = Date.now() + 120000;
        function ready() {
            rig.findWindow();
            if (rig.win && rig.settled()) { rig.steps(rig.journey()); return; }
            if (Date.now() > deadline) { rig.say("error", "no window"); Qt.quit(); return; }
            rig.later(100, ready);
        }
        ready();
    }
    Timer { interval: 2500; running: true; onTriggered: rig.start() }
QML
  cat tools/journey-layout.js
  printf '    function journey() { return [\n'
  cat "$journey"
  printf '    ]; }\n}\n'
} >"$work/cfg/shell.qml"
# the watcher: every 50 ms, how many of runs.log's lines it read and how many of those runs are alive (in /proc and no
# zombie), for the rig's settled(); it ends with the journey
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
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME PATH="$work/bin:$PATH" HOME="$work/home" QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  VITRUVIAN_AGENT_FILE="${VITRUVIAN_AGENT_FILE:-$PWD/tests/fixtures/agent-claude}" \
  timeout "${JOURNEY_TIMEOUT:-600}" quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
kill "$watcher" 2>/dev/null || true
wait "$watcher" 2>/dev/null || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
[[ -f $work/opened ]] && sed 's/^/opened=/' "$work/opened"
grep -E 'qml:.*(Error|TypeError|ReferenceError)|ERROR|is not a type' "$work/log" | grep -v 'HYPRLAND\|window masks' | sed 's/^/qml_error=/' | head -5 || true
# a binding that feeds itself, or a polish that asks for another: the live window froze on one (round 34b)
grep -E 'Binding loop detected|polish\(\) loop' "$work/log" | sed 's/^.*plugin\/qml\///; s/^/qml_loop=/' | head -5 || true
# a journey that did not finish says how far it got and what the log warned of
grep -q 'BENCH done' "$work/log" || {
  echo "journey-bench: did not finish" >&2
  grep -E 'WARN|ERROR|restart|Killed|core dumped' "$work/log" | grep -v 'BENCH' | head -8 >&2
  echo "journey-bench: the last it said:" >&2
  grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | tail -4 >&2
  exit 1
}
# a save that outlives the window may still be writing: the record is read once every run the journey started has ended
for pid in $(sort -u "$work/runs.log"); do
  for _ in $(seq 1200); do
    [[ -e /proc/$pid && $(cut -d' ' -f3 "/proc/$pid/stat" 2>/dev/null) != Z ]] || break
    sleep 0.1
  done
done
[[ -f $work/data/index.jsonl ]] || { echo "saved_count=0"; exit 0; }
tail -n +"$((before + 1))" "$work/data/index.jsonl" | /usr/bin/python3 -I -c '
import json, sys
added = [json.loads(line) for line in sys.stdin if line.strip()]
print("saved_count=%d" % len(added))
for e in added:
    # a Remove or a Restore appends voids: they carry no value of their own (round 25)
    if e.get("void"):
        print("void=%s" % e.get("supersedes"))
    else:
        print("saved_%s=%s" % (e["metric"], e["value"]))
'
