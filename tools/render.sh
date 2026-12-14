#!/usr/bin/env bash
# tools/render.sh VIEW DATA OUT.png [units] [metric]: renders one window view offscreen (D26).
#
# Quickshell runs with QT_QPA_PLATFORM=offscreen and no Wayland display, on a
# throwaway config that copies the installed shell's Commons/ and Ui/ and this
# plugin, against a COPY of the DATA folder (VITRUVIAN_HOME), and saves the
# window with grabToImage. Nothing reaches the live shell or the screen, nothing
# is installed, and no agent is launched (VITRUVIAN_DRY_LAUNCH). VIEW is a
# window payload view (body, health, plan, records, review, add, onboarding,
# checkin) or "" for the card's start view. Prints QML warnings; exit 1 when
# the render did not save. A METRIC opens Definitions at that entry, as a click on its name
# does (D149, D150).
#
#     python3 -B tools/sample_fixture.py "$tmp/sample"
#     tools/render.sh plan "$tmp/sample" /tmp/plan.png
#     tools/render.sh body "$tmp/sample" /tmp/waist.png us waist
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[[ $# -ge 3 ]] || { echo "usage: tools/render.sh VIEW DATA OUT.png [auto|us|metric] [METRIC]" >&2; exit 2; }
view=$1 data=$2 out=$(realpath -m "$3") units=${4:-auto} metric=${5:-}
[[ $metric =~ ^[a-z0-9_]*$ ]] || { echo "render: METRIC is a metric id" >&2; exit 2; }
shell=${OMARCHY_PATH:-/usr/share/omarchy}/shell
[[ -d $shell/Commons ]] || { echo "render: no omarchy shell at $shell" >&2; exit 1; }
work=$(mktemp -d -t vitruvian-render-XXXXXX)
# the run's own Quickshell folder in /run/user goes with it (round 36: nine thousand of them filled it)
qs_clean=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/qs-cleanup.sh
trap 'rm -rf "$work"; "$qs_clean" "$work" || true' EXIT
mkdir -p "$work/cfg/plugin"
cp -r "$shell/Commons" "$shell/Ui" "$work/cfg/"
cp -rL qml bin python data assets "$work/cfg/plugin/"
if [[ -d $data ]]; then cp -a "$data" "$work/data"; else mkdir -p "$work/empty"; fi
home=$work/data
[[ -d $home ]] || home=$work/empty/vitruvian
cat >"$work/cfg/shell.qml" <<QML
import QtQuick
import Quickshell
import "plugin/qml" as V
import "plugin/qml/views" as W

ShellRoot {
    id: rig
    property var win: null
    V.Panel {
        id: panel
        Component.onCompleted: panel.open(JSON.stringify({"view": "$view", "units": "$units"}))
    }
    Timer {
        interval: 2000
        running: "$metric" !== ""
        onTriggered: panel.openReference("$metric")
    }
    Timer {
        interval: 3500
        running: true
        onTriggered: {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].title === "Vitruvian")
                    rig.win = panel.data[i];
            if (!rig.win) {
                console.log("RENDER no window");
                Qt.quit();
                return;
            }
            rig.win.contentItem.children[0].grabToImage(function (result) {
                console.log("RENDER saved", result.saveToFile("$out"));
                Qt.quit();
            });
        }
    }
}
QML
env -u WAYLAND_DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u QT_QPA_PLATFORMTHEME QT_QPA_PLATFORM=offscreen \
  VITRUVIAN_HOME="$home" VITRUVIAN_DRY_LAUNCH=1 PYTHONDONTWRITEBYTECODE=1 \
  timeout 30 quickshell --no-color -vv -p "$work/cfg/shell.qml" >"$work/log" 2>&1 || true
grep -E 'WARN|ERROR' "$work/log" | grep -v 'window masks\|HYPRLAND_INSTANCE_SIGNATURE' || true
grep -q 'RENDER saved true' "$work/log" || { echo "render: not saved" >&2; exit 1; }
echo "rendered $out"
