#!/usr/bin/env bash
# tools/ipc-bench.sh DATA [OUT [WIDTH [HEIGHT]]]: the bar's screenshot aids (its IpcHandler, round 64) called offscreen,
# in the order tools/live_shots.sh calls them, on the real bar widget and the real window.
#
# Like tools/render.sh: nothing installed, nothing on screen, a COPY of DATA ("-" for an empty record), and no agent
# launched. The shell's KeyboardPanel and PopupCard need a Wayland layer shell, so the rig's Ui holds stand-ins
# (tools/ipc-rig/) with the members the bar uses, each a window while it is open. The bar's facade is the shell's own
# PluginBarApi; its shell is a stand-in that mounts the window as Omarchy's shell does, in a Loader active only while it
# is open. The right-click menu is Omarchy's own picker: omarchy-menu-select is a stand-in that logs its rows and chooses
# nothing, as Escape does. Prints one line a step:
#
#     step=<function> view=<the window's view> shown=<the window> hover=<the card> dropdown=<the dropdown> calls=<summons>
#
# then status=<status()'s JSON>, menu=<the rows Omarchy's picker was given> and data_unchanged=1 when the copy of the
# record is byte for byte as it was, else each file that changed (data= lines). Check-in, opened and closed, notes its
# draft's id as left, as a person's open and close does, and nothing else. With OUT, every step's picture: bar.png (at
# 4×), hover.png, dropdown.png, menu.png (the rows as the rig paints them, in place of Omarchy's picker) and one PNG a
# page, at WIDTH × HEIGHT (1100 × 760 by default). KEEP_WORK=PATH keeps the log there and the record's copy at PATH.data.
# THEME=light paints the light fixture theme; VITRUVIAN_TODAY, VITRUVIAN_AGENT_FILE (Claude by default) and the local
# model's stand-ins (VITRUVIAN_MODELS_BIN, tests/standin_models.py) pass through.
set -euo pipefail
[[ $# -ge 1 && $# -le 4 ]] || { echo "usage: tools/ipc-bench.sh DATA [OUT [WIDTH [HEIGHT]]]" >&2; exit 2; }
data=$1 out=${2:-} width=${3:-1100} height=${4:-760}
[[ $data == - ]] || data=$(realpath -- "$data")
[[ -z $out ]] || out=$(realpath -m -- "$out")
cd "$(dirname "${BASH_SOURCE[0]}")/.."
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "ipc-bench: no omarchy shell at $shell" >&2; exit 1; }
[[ $data == - || -d $data ]] || { echo "ipc-bench: no folder $data" >&2; exit 1; }
[[ $width =~ ^[0-9]+$ && $height =~ ^[0-9]+$ ]] || { echo "ipc-bench: WIDTH and HEIGHT are numbers" >&2; exit 2; }
theme=${THEME:-dark}
[[ $theme == dark || $theme == light ]] || { echo "ipc-bench: THEME is dark or light" >&2; exit 2; }
[[ -z $out ]] || mkdir -p "$out"
work=$(mktemp -d -t vitruvian-ipc-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap '[[ -n ${KEEP_WORK:-} ]] && { cp "$work/log" "$KEEP_WORK"; cp -a "$work/data" "$KEEP_WORK.data"; }; rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin" "$work/bin" "$work/home/.local/state/omarchy/current/theme"
cp "tests/fixtures/theme-$theme/colors.toml" "$work/home/.local/state/omarchy/current/theme/"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp tools/ipc-rig/KeyboardPanel.qml tools/ipc-rig/PopupCard.qml "$work/cfg/Ui/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
# every step waits on the window, never on the clock alone (D468): the shared rig
source tools/bench-rig.sh
rig_engine "$work"
sed -i "s/^        implicitWidth: 1100$/        implicitWidth: $width/; s/^        readonly property int askedHeight: 760$/        readonly property int askedHeight: $height/" "$work/cfg/plugin/qml/Panel.qml"
grep -q "askedHeight: $height$" "$work/cfg/plugin/qml/Panel.qml" || { echo "ipc-bench: Panel.qml has no askedHeight: 760" >&2; exit 1; }
if [[ $data == - ]]; then mkdir -p "$work/data"; else cp -a "$data" "$work/data"; fi
# what the record held before: every file's name and bytes
fingerprint() { (cd "$work/data" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum); }
fingerprint >"$work/before"
# Omarchy's picker waits, as the real one does, until its menu is hidden or 30 s pass, then chooses nothing
cat >"$work/bin/omarchy-menu-select" <<SH
#!/usr/bin/env bash
printf "%s\\n" "\$@" >"$work/menu.log"
for _ in \$(seq 1 300); do [[ -e "$work/menu.done" ]] && break; sleep 0.1; done
rm -f "$work/menu.done"
exit 1
SH
for stub in xdg-open wl-copy omarchy-agent omarchy-menu; do
  printf '#!/usr/bin/env bash\necho "%s $*" >>"%s/opened"\n' "$stub" "$work" >"$work/bin/$stub"
done
# the shell's IPC: hiding Omarchy's menu ends its picker, as the real menu's cancel does (round 65, K1)
cat >"$work/bin/omarchy-shell" <<SH
#!/usr/bin/env bash
if [[ "\$*" == "-q shell hide omarchy.menu" ]]; then echo hidden >>"$work/menu-hidden"; : >"$work/menu.done"; exit 0; fi
echo "omarchy-shell \$*" >>"$work/opened"
SH
chmod +x "$work/bin/"*
sed "s|@OUT@|$out|" >"$work/cfg/shell.qml" <<'QML'
import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "plugin/qml" as V
// Plan loads SetupForm from its own folder: the import makes that folder known (tools/render.sh)
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    // tools/live_shots.sh's order: the bar, the hover card, the dropdown, the menu, every page, then closed
    property var steps: ["status", "hover", "close", "dropdown", "close", "menu", "closeMenu", "body", "health", "plan", "setup", "records", "add", "definitions", "checkin", "details", "onboarding", "close", "status"]
    property int at: 0
    property string out: "@OUT@"
    property var calls: []
    property var backed: []
    property string payload: ""
    property bool panelOpen: false
    property var menuRows: []
    // the window the shared rig waits for first (tools/bench-rig.sh): here, the bar's
    property var win: null
    // what the rig waits on: the bar's engine and window, and the window's engine once it is loaded
    property QtObject panel: QtObject {
        readonly property var card: widget.card
        // gathered at the start and each time the window loads or goes (a list property binds to nothing)
        property var data: []
    }
    function gather() {
        const out = [barWin];
        for (let i = 0; i < widget.data.length; i++)
            out.push(widget.data[i]);
        if (loader.item)
            for (let i = 0; i < loader.item.data.length; i++)
                out.push(loader.item.data[i]);
        rig.panel.data = out;
    }
    // @RIG@
    function say(k, v) {
        console.log("BENCH " + k + "=" + String(v).replace(/\n/g, " / "));
    }
    QtObject {
        id: stubShell
        function summon(id, payload) {
            rig.calls.push(JSON.parse(payload).view || "start");
            rig.payload = payload;
            if (loader.item)
                loader.item.open(payload);
            else
                rig.panelOpen = true;
            return true;
        }
        function hide(id) {
            if (loader.item && typeof loader.item.close === "function")
                loader.item.close();
            rig.panelOpen = false;
            return true;
        }
    }
    // the window as Omarchy's shell mounts a panel plugin: loaded while open, gone when hidden
    Loader {
        id: loader
        source: "plugin/qml/Panel.qml"
        active: rig.panelOpen
        onItemChanged: rig.gather()
        onLoaded: {
            item.shell = stubShell;
            item.open(rig.payload);
        }
    }
    PluginBarApi {
        id: barApi
        pluginId: "io.github.nathankramm.vitruvian"
        moduleName: "vitruvian"
        shell: stubShell
        foreground: Commons.Color.bar.text
        barForeground: Commons.Color.bar.text
        background: Commons.Color.bar.background
        urgent: Commons.Color.urgent
        fontFamily: Style.font.family
        barSize: Style.bar.sizeHorizontal
    }
    FloatingWindow {
        id: barWin
        title: "Vitruvian"
        implicitWidth: 3 * Style.bar.sizeHorizontal
        implicitHeight: Style.bar.sizeHorizontal
        color: Commons.Color.bar.background
        Rectangle {
            id: barBox
            anchors.fill: parent
            color: Commons.Color.bar.background
            V.BarWidget {
                id: widget
                anchors.centerIn: parent
                bar: barApi
                Component.onCompleted: rig.gather()
            }
        }
    }
    // the rows Omarchy's picker is given, painted plainly on the popups' colors: the picker itself is Omarchy's
    FloatingWindow {
        id: menuWin
        title: "rig-menu"
        visible: rig.menuRows.length > 0
        implicitWidth: 360
        implicitHeight: rows.implicitHeight + 24
        color: Commons.Color.popups.background
        Rectangle {
            id: menuBox
            anchors.fill: parent
            color: Commons.Color.popups.background
            Column {
                id: rows
                x: 12
                y: 12
                spacing: 6
                Repeater {
                    model: rig.menuRows
                    Text {
                        required property string modelData
                        required property int index
                        text: modelData
                        color: Commons.Color.popups.text
                        font.family: Style.font.family
                        font.pixelSize: Style.font.body
                        font.bold: index === 0
                    }
                }
            }
        }
    }
    function ipc() {
        for (var i = 0; i < widget.data.length; i++)
            if (widget.data[i] && widget.data[i].target === "io.github.nathankramm.vitruvian")
                return widget.data[i];
        return null;
    }
    function titled(parent, title) {
        if (!parent)
            return null;
        for (var i = 0; i < parent.data.length; i++)
            if (parent.data[i] && parent.data[i].title === title)
                return parent.data[i];
        return null;
    }
    function window() {
        return rig.titled(loader.item, "Vitruvian");
    }
    function grab(win, item, name, then, scale) {
        if (rig.out === "" || !win || !win.visible) {
            then();
            return;
        }
        var k = scale || 1;
        var ok = item.grabToImage(function (r) {
            rig.say("shot", r.saveToFile(rig.out + "/" + name + ".png") ? name : "failed " + name);
            then();
        }, Qt.size(item.width * k, item.height * k));
        if (!ok) {
            rig.say("shot", "failed " + name);
            then();
        }
    }
    // the window paints its color behind its content, which a grab of that content leaves out: the same color under
    // it, so a page's picture is opaque, as on screen
    function backdrop(w) {
        var top = w.contentItem.children[0];
        if (rig.out === "" || !top || rig.backed.indexOf(top) >= 0)
            return;
        var under = Qt.createQmlObject("import QtQuick\nRectangle { z: -1000; anchors.fill: parent }", top, "backdrop");
        under.color = w.color;
        rig.backed.push(top);
    }
    // the menu's rows, as BarWidget.openMenu gives them to omarchy-menu-select
    function menuOf() {
        var m = widget.card ? widget.card.menu : null;
        if (!m)
            return [];
        var labels = [m.title];
        for (var i = 0; i < m.items.length; i++)
            labels.push(m.items[i].label);
        return labels;
    }
    function picture(name, then) {
        var w = rig.window();
        if (name === "status")
            rig.grab(barWin, barBox, "bar", then, 4);
        else if (name === "hover")
            rig.grab(rig.titled(widget, "rig-hover"), rig.titled(widget, "rig-hover").frame, "hover", then);
        else if (name === "dropdown")
            rig.grab(rig.titled(widget, "rig-dropdown"), rig.titled(widget, "rig-dropdown").frame, "dropdown", then);
        else if (name === "menu") {
            rig.menuRows = rig.menuOf();
            rig.later(300, function () {
                rig.grab(menuWin, menuBox, "menu", function () {
                    rig.menuRows = [];
                    then();
                });
            });
        } else if (name !== "close" && w) {
            rig.backdrop(w);
            rig.grab(w, w.contentItem.children[0], name, then);
        } else
            then();
    }
    // the window's own status (round 65, K4), {} while it isn't loaded
    function windowStatus() {
        var it = loader.item;
        for (var i = 0; it && i < it.data.length; i++)
            if (it.data[i] && it.data[i].target === "io.github.nathankramm.vitruvian.window")
                return JSON.parse(it.data[i].status());
        return {};
    }
    function report(name, paintedAtCall) {
        var st = JSON.parse(rig.ipc().status());
        var w = rig.window();
        var ws = rig.windowStatus();
        rig.say("step", name + " view=" + (loader.item ? loader.item.view : "") + " shown=" + (w !== null && w.visible) + " hover=" + st.hover + " dropdown=" + st.dropdown + " menu=" + st.menu + " rect=" + st.rect.join(",") + " painted_at_call=" + paintedAtCall + " painted=" + (ws.painted === true) + " calls=" + rig.calls.join(","));
        rig.calls = [];
    }
    // a page's picture waits for the window's own painted, as live_shots.sh does, at most 10 s
    function whenPainted(then) {
        var deadline = Date.now() + 10000;
        function look() {
            if (rig.windowStatus().painted === true || Date.now() > deadline || !loader.item) {
                then();
                return;
            }
            rig.later(50, look);
        }
        look();
    }
    function next() {
        if (rig.at >= rig.steps.length) {
            rig.say("status", rig.ipc().status());
            rig.say("done", 1);
            Qt.quit();
            return;
        }
        var name = rig.steps[rig.at];
        rig.at += 1;
        rig.ipc()[name]();
        // what the window's status said the moment its page was asked for: a page not yet painted
        var atCall = rig.windowStatus().painted === true;
        // the popups and the menu wait 1.2 s, then until nothing is in flight; a page, until the window says painted
        rig.later(1200, function () {
            rig.whenPainted(function () {
                rig.report(name, atCall);
                rig.picture(name, rig.next);
            });
        });
    }
    Component.onCompleted: rig.whenUp(function () {
        rig.gather();
        if (rig.ipc() === null) {
            rig.say("ipc", "missing");
            Qt.quit();
            return;
        }
        var missing = rig.steps.filter(k => typeof rig.ipc()[k] !== "function");
        if (missing.length > 0) {
            rig.say("missing", missing.join(","));
            Qt.quit();
            return;
        }
        rig.next();
    })
}
QML
rig_waits "$work/cfg/shell.qml" "$work"
rig_watch "$work"
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen HOME="$work/home" PATH="$work/bin:$PATH" \
  VITRUVIAN_HOME="$work/data" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  VITRUVIAN_AGENT_FILE="${VITRUVIAN_AGENT_FILE:-$PWD/tests/fixtures/agent-claude}" \
  timeout 300 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
rig_unwatch
# a save that outlives the window has ended before the record is read again
rig_ended "$work"
grep -E 'WARN|ERROR' "$work/log" | grep -v 'window masks\|HYPRLAND_INSTANCE_SIGNATURE' | sed 's/^/warning=/' || true
grep -o 'BENCH .*' "$work/log" | sed 's/^BENCH //'
[[ -f $work/menu.log ]] && echo "menu=$(paste -sd '|' "$work/menu.log")"
[[ -f $work/menu-hidden ]] && echo "menu_hidden=$(wc -l <"$work/menu-hidden")"
[[ -f $work/opened ]] && sed 's/^/opened=/' "$work/opened"
fingerprint >"$work/after"
if cmp -s "$work/before" "$work/after"; then echo "data_unchanged=1"; else echo "data_unchanged=0"; diff "$work/before" "$work/after" | sed 's/^/data=/' || true; fi
grep -q 'BENCH done=1' "$work/log" || { echo "ipc-bench: the steps did not finish" >&2; exit 1; }
