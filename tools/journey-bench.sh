#!/usr/bin/env bash
# tools/journey-bench.sh DATA VIEW JOURNEY.js [WIDTH [HEIGHT]]: one journey through the real window, offscreen,
# with real clicks and keys (the seamless audit's journeys, D187).
#
# Like tools/render.sh: nothing installed, nothing on screen, a COPY of DATA ("-" for an empty record). The
# window opens at VIEW ("" for the card's own start) and WIDTH × HEIGHT (1100 × 760 by default; QT_SCALE_FACTOR
# passes through, as a system scale), then runs JOURNEY.js: the body
# of a JavaScript array of steps, as round 12's rig took them. A number waits that many ms; a function runs;
# {wait: "text"} and {gone: "text"} wait for painted text; {until: fn} waits for a test. rig.layout() measures the
# loaded view against the layout rules (tools/journey-layout.js, round 18). The rig's helpers:
# click(text), clickItem(item), byText(text), byName(objectName), allNamed(objectName), key(k, mods), type(s),
# enter(), tab(), esc(), say(key, value), view() (the loaded view), ci() (the check-in), hide() and show() (the
# window closed and opened again), tabs() (the tab buttons painted), shot(path) (the window as a PNG), data() (the
# record's folder, the copy), run(argv) (a process: a stand-in for the agent a click opened, tests/standin_agent.py,
# since the bench never launches one), rig.repo (this repo) and rig.memo (an object a journey keeps values in).
#
# xdg-open, wl-copy, omarchy-agent, omarchy-menu and omarchy-shell are stand-ins that only log their arguments: the bench prints them as
# opened=<args>. VITRUVIAN_TODAY passes through, and so does VITRUVIAN_AGENT_FILE, Claude by default
# (tests/fixtures/agent-claude). Prints key=value lines, then saved_count and one
# saved_<metric>=<value> per entry the journey added to the record.
set -euo pipefail
[[ $# -ge 3 && $# -le 5 ]] || { echo "usage: tools/journey-bench.sh DATA VIEW JOURNEY.js [WIDTH [HEIGHT]]" >&2; exit 2; }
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
# text's color, and no rule can tell a link from a line (round 20)
cp tests/fixtures/theme-dark/colors.toml "$work/home/.local/state/omarchy/current/theme/"
# TEXT_SIZE sets the shell's own text size, [font] base-size, as a person sets it (round 38, M24: 16 px)
[[ -n ${TEXT_SIZE:-} ]] && { mkdir -p "$work/home/.config/omarchy"; printf "[font]\nbase-size = %s\n" "$TEXT_SIZE" >"$work/home/.config/omarchy/shell.toml"; }
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -r qml bin python data assets "$work/cfg/plugin/"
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
  sed "s|@VIEW@|$view|; s|@REPO@|$PWD|" <<'QML'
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
    property var memo: ({})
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
            if (hit || typeof it.text !== "string" || !it.text || it.font === undefined) return;
            var p = rig.plain(it.text);
            if ((exact ? p === t : p.indexOf(t) >= 0) && rig.shownChain(it)) hit = it;
        });
        return hit;
    }
    function byName(n) { var hit = null; rig.each(rig.top(), function (it) { if (!hit && it.objectName === n && rig.shownChain(it)) hit = it; }); return hit; }
    function allNamed(n) { var o = []; rig.each(rig.top(), function (it) { if (it.objectName === n && rig.shownChain(it)) o.push(it); }); return o; }
    // every painted text, in reading order, joined: what a person sees
    function texts() {
        var o = [];
        rig.each(rig.top(), function (it) {
            if (typeof it.text !== "string" || !it.text || it.font === undefined || !rig.shownChain(it) || it.toString().indexOf("TextInput") >= 0) return;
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
    function run(argv) { var p = Qt.createQmlObject("import Quickshell.Io; Process {}", rig); p.command = argv; p.running = true; }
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
        if (typeof s === "number") { rig.later(s, function () { rig.steps(rest); }); return; }
        if (typeof s === "function") { try { s(); } catch (e) { rig.say("miss", "step threw " + e); } rig.later(400, function () { rig.steps(rest); }); return; }
        var test = s.until ? s.until : (s.wait ? function () { return rig.byText(s.wait) !== null; } : function () { return rig.byText(s.gone) === null; });
        var tries = 0;
        function poll() {
            if (test()) { rig.later(200, function () { rig.steps(rest); }); return; }
            tries += 1;
            if (tries > (s.tries || 60)) { rig.say("miss", "wait " + (s.wait || s.gone || "until")); rig.steps(rest); return; }
            rig.later(100, poll);
        }
        poll();
    }
    function start() {
        rig.findWindow();
        if (!rig.win) { rig.say("error", "no window"); Qt.quit(); return; }
        rig.steps(rig.journey());
    }
    Timer { interval: 2500; running: true; onTriggered: rig.start() }
QML
  cat tools/journey-layout.js
  printf '    function journey() { return [\n'
  cat "$journey"
  printf '    ]; }\n}\n'
} >"$work/cfg/shell.qml"
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE PATH="$work/bin:$PATH" HOME="$work/home" QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  VITRUVIAN_AGENT_FILE="${VITRUVIAN_AGENT_FILE:-$PWD/tests/fixtures/agent-claude}" \
  timeout "${JOURNEY_TIMEOUT:-90}" quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -o 'BENCH [a-z0-9_]*=.*' "$work/log" | sed 's/^BENCH //' || true
[[ -f $work/opened ]] && sed 's/^/opened=/' "$work/opened"
grep -E 'qml:.*(Error|TypeError|ReferenceError)|ERROR|is not a type' "$work/log" | grep -v 'HYPRLAND\|window masks' | sed 's/^/qml_error=/' | head -5 || true
# a binding that feeds itself, or a polish that asks for another: the live window froze on one (round 34b)
grep -E 'Binding loop detected|polish\(\) loop' "$work/log" | sed 's/^.*plugin\/qml\///; s/^/qml_loop=/' | head -5 || true
grep -q 'BENCH done' "$work/log" || { echo "journey-bench: did not finish" >&2; grep -E 'WARN|ERROR' "$work/log" | head >&2; exit 1; }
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
