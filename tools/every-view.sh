#!/usr/bin/env bash
# tools/every-view.sh OUT: every view, offscreen, for three synthetic people, at the usual size (1100 × 760) and at
# 760 px (round 64, item 4b). Each person's pictures go to OUT/<person>-<width>/ through tools/ipc-bench.sh: the bar
# (at 4×), the hover card, the dropdown, the right-click menu's rows, and every page (Body, Health, Plan, Your setup,
# Records, Add, Definitions, Check-in, Details, Onboarding), with bench.txt, what the bench said. The people:
#
#     first-run     an empty record
#     mid-journey   tools/sample_fixture.py --audit: values waiting on their document's line, a date it asks, the local
#                   model chosen to read documents
#     near-ideal    tools/sample_fixture.py --near: his waist 0.7 in over; and Add's memory warning, add-memory.png,
#                   through tools/journey-bench.sh with real clicks
#
# and mid-journey once more on the light theme, OUT/mid-journey-light-1100/. The local model is a stand-in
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
        { until: function () { var b = rig.byName("drop-send"); return b !== null && rig.shownChain(b); } },
        function () { rig.clickItem(rig.byName("drop-send")); },
        { until: function () { var b = rig.byName("memory-other"); return b !== null && rig.shownChain(b); } },
        600,
        function () {
            // the window's color under its content, as ipc-bench.sh lays it: the grab leaves it out (round 64)
            var top = rig.win.contentItem.children[0];
            Qt.createQmlObject("import QtQuick\nRectangle { z: -1000; anchors.fill: parent }", top, "backdrop").color = rig.win.color;
            rig.shot("@SHOT@");
        },
        1500,
JS

summary=()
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
for width in 1100 760; do
  BENCH_ENV=(env)
  one first-run - "$width" "$out/first-run-$width"
  one mid-journey "$work/mid-journey" "$width" "$out/mid-journey-$width"
  one near-ideal "$work/near-ideal" "$width" "$out/near-ideal-$width"
  sed "s|@SHOT@|$out/near-ideal-$width/add-memory.png|" "$work/memory.js" >"$work/memory-$width.js"
  tools/journey-bench.sh "$work/near-ideal" add "$work/memory-$width.js" "$width" >"$out/near-ideal-$width/add-memory.txt" 2>&1 || true
  [[ -f $out/near-ideal-$width/add-memory.png ]] && summary+=("near-ideal $width: add-memory.png") ||
    summary+=("near-ideal $width: add-memory.png MISSING (add-memory.txt)")
done
BENCH_ENV=(env THEME=light)
one mid-journey-light "$work/mid-journey" 1100 "$out/mid-journey-light-1100"
printf '%s\n' "${summary[@]}"
