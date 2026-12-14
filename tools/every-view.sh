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
#
# and mid-journey and ask-days once more on the light theme, OUT/<person>-light-<width>/. The local model is a stand-in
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
done
BENCH_ENV=(env THEME=light VITRUVIAN_THEME_DIR="$PWD/tests/fixtures/theme-light")
one mid-journey-light "$work/mid-journey" 1100 "$out/mid-journey-light-1100"
for width in 1100 760; do
  one ask-days-light "$work/ask-days" "$width" "$out/ask-days-light-$width"
  journeyed ask-days-light "$work/ask-days" plan "$work/prompts.js" "$width" "$out/ask-days-light-$width" prompts \
    $prompt_shots
  journeyed ask-days-light "$work/ask-days" plan "$work/keep.js" "$width" "$out/ask-days-light-$width" keep \
    after-keep.png
done
printf '%s\n' "${summary[@]}"
