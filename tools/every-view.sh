#!/usr/bin/env bash
# tools/every-view.sh OUT: every view, offscreen, for three synthetic people, at the usual size (1100 × 760) and at
# 760 px (round 64, item 4b). Each person's pictures go to OUT/<person>-<width>/ through tools/ipc-bench.sh: the bar
# (at 4×), the hover card, the dropdown, the right-click menu's rows, and every page (Body, Health, Plan, Your setup,
# Records, Add, Definitions, Check-in, Details, Onboarding), with bench.txt, what the bench said. The people:
#
#     first-run     an empty record
#     mid-journey   tools/sample_fixture.py --audit: values waiting on their document's line, a date it asks, the local
#                   model chosen to read documents
#     near-ideal    tools/sample_fixture.py --near: his waist 0.7 in over; and Add's question and memory warning,
#                   add-question.png and add-memory.png, through tools/journey-bench.sh with real clicks
#     ask-days      tools/sample_fixture.py --days: Your setup on Monday to Thursday as Ask's agent left it, its plan on
#                   those days; and through tools/journey-bench.sh with real clicks, dark and light: the change's line
#                   (setup-change.png), Ask's question (ask-question.png), Rewrite plan's (plan-question.png), and the
#                   window after Undo (after-undo.png, Your setup back to 3 days a week; setup-after-undo.png)
#                   and after Keep (after-keep.png, round 71)
#     returning     tools/sample_fixture.py --audit dated 45 days ago (round 72): Daily's newest data is old, the export
#                   in Downloads was imported 10 days ago (Added), a picture whose name says nothing of health waits
#                   behind Show all files (add-list.png, add-all.png), the document's notice was checked 8 days ago
#                   and is gone from Records, and onboarding's agent step before and after Test it
#                   (onboarding-before-test.png, onboarding-after-test.png), dark and light
#
# and mid-journey, ask-days and returning once more on the light theme, OUT/<person>-light-<width>/. The local model is a stand-in
# (tests/standin_models.py): installed, not running, and short of memory (12 GB free for a 19.2 GB model), so Add offers
# it and warns. Nothing installed, nothing on screen, no agent and no model started. Ends with one line a person and
# width: its pictures, and whether every bench finished, logged no warning and left its record as it was.
set -euo pipefail
[[ $# -eq 1 ]] || { echo "usage: tools/every-view.sh OUT" >&2; exit 2; }
out=$(realpath -m -- "$1")
cd "$(dirname "${BASH_SOURCE[0]}")/.."
work=$(mktemp -d -t vitruvian-views-XXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out" "$work/models/bin" "$work/downloads" "$work/home"
printf '#!/bin/sh\nexec /usr/bin/python3 -I -B %q omarchy "$@"\n' "$PWD/tests/standin_models.py" >"$work/models/bin/omarchy"
printf '#!/bin/sh\nexit 0\n' >"$work/models/bin/pi"
chmod +x "$work/models/bin/omarchy" "$work/models/bin/pi"
cat >"$work/models/list.json" <<'JSON'
[{"id": "qwen3-30b-a3b", "kind": "text", "name": "Qwen3 30B", "installed": true, "active": false, "best": true, "ram_gib": 19.2},
 {"id": "gemma3-4b", "kind": "text", "name": "Gemma 3 4B", "installed": true, "active": false, "best": false, "ram_gib": 5.1}]
JSON
printf 'MemTotal:       33554432 kB\nMemAvailable:   %d kB\n' $((12 * 1024 * 1024)) >"$work/models/meminfo"
# a lab report Add lists by its own text (D512): a text file never is
python3 -B -c 'import sys; sys.path.insert(0, "tools"); import synthetic_pdf
open(sys.argv[1], "wb").write(synthetic_pdf.document(["LDL 104 mg/dL", "HDL 52 mg/dL"]))' "$work/downloads/synthetic-lipids.pdf"
export VITRUVIAN_MODELS_BIN=$work/models/bin STANDIN_MODELS=$work/models VITRUVIAN_MEMINFO=$work/models/meminfo
export VITRUVIAN_DOWNLOADS=$work/downloads PYTHONDONTWRITEBYTECODE=1
python3 -B tools/sample_fixture.py "$work/mid-journey" --audit >/dev/null
python3 -B tools/sample_fixture.py "$work/near-ideal" --near >/dev/null
python3 -B tools/sample_fixture.py "$work/ask-days" --days >/dev/null
HOME=$work/home VITRUVIAN_HOME=$work/mid-journey VITRUVIAN_DRY_LAUNCH=1 bin/vitruvian reader-set local >/dev/null

# round 72: the person back 45 days on. Add lists a sample's own downloads/ (D66): there, the sample's export,
# imported 10 days ago by a run that kept its size; a new lab report; a picture whose name says health and one whose
# name doesn't; the sample's eight scans left out, so the list is these. His document's notice was checked 8 days
# ago: a week on, it has ended on its own
python3 -B tools/sample_fixture.py "$work/returning" --audit --today "$(date -d '45 days ago' +%F)" >/dev/null
rm -f "$work/returning/downloads/sample-scan-0"{1,2,3,4,5,6,7,8}.pdf
cp -p "$work/downloads/synthetic-lipids.pdf" "$work/returning/downloads/"
printf '\x89PNG\r\n\x1a\n' >"$work/returning/downloads/Lab results.png"
printf '\x89PNG\r\n\x1a\n' >"$work/returning/downloads/IMG_2041.png"
python3 -I -B - "$work/returning" "$work/returning/downloads/export.zip" <<'PY'
import datetime as dt
import json
import os
import sys

home, export = sys.argv[1], sys.argv[2]
now = dt.datetime.now().astimezone()
run = "01JR7200000000000000000RTN"
started = now - dt.timedelta(days=10)
checked = now - dt.timedelta(days=8)
log = {"format": 1, "id": run, "source": "apple_health", "name": "export.zip", "size": os.path.getsize(export),
       "started": started.isoformat(timespec="seconds"), "state": "done"}
os.makedirs(os.path.join(home, "imports"), mode=0o700, exist_ok=True)
with open(os.path.join(home, "intake.json"), encoding="utf-8") as f:
    banner = json.load(f)
banner["at"] = checked.isoformat(timespec="seconds")
# each file as old as what it tells: the status line counts a result's age by its file's time
for name, value, when in (
    (os.path.join("imports", run + ".json"), log, started),
    ("intake.json", banner, checked),
    ("status.json", None, now - dt.timedelta(days=45)),
):
    path = os.path.join(home, name)
    if value is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(value, f)
        os.chmod(path, 0o600)
    os.utime(path, (when.timestamp(), when.timestamp()))
PY

# Add's memory warning: the local model chosen with a real click, a document's Add, then its question
cat >"$work/memory.js" <<'JS'
        { wait: "Read documents with:" },
        function () { rig.clickItem(rig.byName("reader-local")); },
        { until: function () { return rig.byName("reader-local").selected === true; } },
        function () {
            var add = null;
            rig.each(rig.byName("add-file"), function (it) {
                if (!add && it.text === "Add" && it.clicked !== undefined) add = it;
            });
            rig.clickItem(add);
        },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/add-question.png"); },
        function () { rig.clickItem(rig.byName("drop-ask-go")); },
        { until: function () { var b = rig.byName("memory-ask-cancel"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/add-memory.png"); },
        1500,
JS

# a journey's picture: the window's color laid under its content once, as ipc-bench.sh lays it, since the grab leaves
# it out (round 64)
cat >"$work/shot.js" <<'JS'
        function () {
            rig.memo.shot = function (path) {
                if (!rig.memo.backdrop) {
                    var top = rig.win.contentItem.children[0];
                    rig.memo.backdrop = Qt.createQmlObject("import QtQuick\nRectangle { z: -1000; anchors.fill: parent }", top, "backdrop");
                    rig.memo.backdrop.color = rig.win.color;
                }
                rig.shot(path);
            };
        },
JS

# round 70: the change Ask's agent made, each question in its box, and Undo, with real clicks on the Plan tab
cat >"$work/prompts.js" <<'JS'
        { until: function () { var l = rig.byName("setup-change"); return l !== null && rig.shownChain(l); } },
        600,
        function () { rig.memo.shot("@DIR@/setup-change.png"); },
        function () { rig.click("Ask your agent", true); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/ask-question.png"); },
        function () { rig.clickItem(rig.byName("agent-confirm-cancel")); },
        { until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },
        function () { rig.clickItem(rig.byName("plan-make")); },
        { wait: "Nothing has changed since your plan was written." },
        function () { rig.click("Rewrite plan", false); },
        { until: function () { var c = rig.byName("agent-confirm-go"); return c !== null && rig.shownChain(c); } },
        600,
        function () { rig.memo.shot("@DIR@/plan-question.png"); },
        function () { rig.esc(); },
        { until: function () { var c = rig.byName("agent-confirm"); return c === null || !rig.shownChain(c); } },
        function () { rig.clickItem(rig.byName("setup-change-go")); },
        { wait: "Your setup is back to 3" },
        600,
        function () { rig.memo.shot("@DIR@/after-undo.png"); },
        function () { rig.clickItem(rig.byName("edit-setup")); },
        { wait: "Where you train" },
        600,
        function () { rig.memo.shot("@DIR@/setup-after-undo.png"); },
JS

prompt_shots="setup-change.png ask-question.png plan-question.png after-undo.png setup-after-undo.png"

# round 72: Add's list with what was added, then Show all files with a real click
cat >"$work/show-all.js" <<'JS'
        { until: function () { var l = rig.byName("add-show-all"); return l !== null && rig.shownChain(l); } },
        function () { rig.bring(rig.byName("add-show-all")); },
        600,
        function () { rig.memo.shot("@DIR@/add-list.png"); },
        function () { rig.clickItem(rig.byName("add-show-all")); },
        { wait: "IMG_2041.png" },
        function () { var s = rig.scroller(); s.contentY = s.maxY; },
        600,
        function () { rig.memo.shot("@DIR@/add-all.png"); },
JS

# round 72: onboarding's agent step, one go-ahead before Test it and one after; the stand-in's answer is written as
# tests/test_one_go_ahead.py writes it, into the window's own copy of the folder
cat >"$work/onboarding.js" <<'JS'
        { until: function () { var b = rig.byName("onboarding-test-agent"); return b !== null && rig.shownChain(b); } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-before-test.png"); },
        function () { rig.clickItem(rig.byName("onboarding-test-agent")); },
        1500,
        function () { rig.run(["/usr/bin/python3", "-I", "-c", "import sys; open(sys.argv[1], 'w').write('{\"ok\": true}')", rig.data() + "/agent-test.json"]); },
        { until: function () { var b = rig.byName("onboarding-agent-next"); return b !== null && b.primary === true; } },
        600,
        function () { rig.memo.shot("@DIR@/onboarding-after-test.png"); },
JS

# round 71: Keep ends the line, and the plan for the new days stays, with a real click
cat >"$work/keep.js" <<'JS'
        { until: function () { var l = rig.byName("setup-change"); return l !== null && rig.shownChain(l); } },
        function () { rig.clickItem(rig.byName("setup-change-cancel")); },
        { until: function () { var l = rig.byName("setup-change"); return l === null || !rig.shownChain(l); } },
        600,
        function () { rig.memo.shot("@DIR@/after-keep.png"); },
JS
summary=()
# journeyed PERSON DATA VIEW JOURNEY.js WIDTH DIR NAME SHOT...: a journey with real clicks, its pictures into DIR
journeyed() {
  local person=$1 data=$2 view=$3 steps=$4 width=$5 dir=$6 name=$7
  shift 7
  mkdir -p "$dir"
  { cat "$work/shot.js"; sed "s|@DIR@|$dir|g" "$steps"; } >"$dir/$name.js"
  "${BENCH_ENV[@]}" tools/journey-bench.sh "$data" "$view" "$dir/$name.js" "$width" >"$dir/$name.txt" 2>&1 || true
  rm -f "$dir/$name.js"
  local shot
  for shot in "$@"; do
    [[ -f $dir/$shot ]] && summary+=("$person $width: $shot") || summary+=("$person $width: $shot MISSING ($name.txt)")
  done
}
one() {
  local person=$1 data=$2 width=$3 dir=$4
  mkdir -p "$dir"
  local said=0
  "${BENCH_ENV[@]}" tools/ipc-bench.sh "$data" "$dir" "$width" >"$dir/bench.txt" 2>&1 || said=$?
  local pictures warnings done record
  pictures=$(find "$dir" -maxdepth 1 -name '*.png' | wc -l)
  warnings=$(grep -c '^warning=' "$dir/bench.txt" || true)
  done=$(grep -c '^done=1$' "$dir/bench.txt" || true)
  # Check-in, opened and closed, notes its draft's id as left, and the store's empty lock with it: nothing else may change
  record=changed
  if grep -q '^data_unchanged=1$' "$dir/bench.txt"; then
    record=unchanged
  elif ! grep '^data=[<>]' "$dir/bench.txt" | grep -qv '\./checkin-draft\.json$\|\./\.lock$'; then
    record="unchanged but check-in's note"
  fi
  summary+=("$person $width: $pictures pictures, finished=$done exit=$said warnings=$warnings record $record")
}
# returning PERSON WIDTH DIR: round 72's person, every page and both journeys
returning() {
  local person=$1 width=$2 dir=$3
  one "$person" "$work/returning" "$width" "$dir"
  journeyed "$person" "$work/returning" add "$work/show-all.js" "$width" "$dir" show-all add-list.png add-all.png
  journeyed "$person" "$work/returning" onboarding "$work/onboarding.js" "$width" "$dir" onboarding \
    onboarding-before-test.png onboarding-after-test.png
}
# the engine's colors from the shell's own theme: a caller's VITRUVIAN_THEME_DIR painted round 71's light pictures
# in the dark theme's accent and attention
for width in 1100 760; do
  BENCH_ENV=(env THEME=dark VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-dark")
  one first-run - "$width" "$out/first-run-$width"
  one mid-journey "$work/mid-journey" "$width" "$out/mid-journey-$width"
  one near-ideal "$work/near-ideal" "$width" "$out/near-ideal-$width"
  journeyed near-ideal "$work/near-ideal" add "$work/memory.js" "$width" "$out/near-ideal-$width" add-memory \
    add-question.png add-memory.png
  one ask-days "$work/ask-days" "$width" "$out/ask-days-$width"
  journeyed ask-days "$work/ask-days" plan "$work/prompts.js" "$width" "$out/ask-days-$width" prompts $prompt_shots
  journeyed ask-days "$work/ask-days" plan "$work/keep.js" "$width" "$out/ask-days-$width" keep after-keep.png
  returning returning "$width" "$out/returning-$width"
done
BENCH_ENV=(env THEME=light VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-light")
one mid-journey-light "$work/mid-journey" 1100 "$out/mid-journey-light-1100"
for width in 1100 760; do
  one ask-days-light "$work/ask-days" "$width" "$out/ask-days-light-$width"
  journeyed ask-days-light "$work/ask-days" plan "$work/prompts.js" "$width" "$out/ask-days-light-$width" prompts \
    $prompt_shots
  journeyed ask-days-light "$work/ask-days" plan "$work/keep.js" "$width" "$out/ask-days-light-$width" keep \
    after-keep.png
  returning returning-light "$width" "$out/returning-light-$width"
done
printf '%s\n' "${summary[@]}"
