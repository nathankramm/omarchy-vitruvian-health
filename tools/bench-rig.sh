#!/usr/bin/env bash
# tools/bench-rig.sh: what the offscreen benches share to wait on the window, never on the clock (D461, D468).
# Sourced by a bench, which has copied the plugin to WORK/cfg/plugin and written WORK/cfg/shell.qml:
#
#   rig_engine WORK     the copy's bin/vitruvian notes each run's process id in WORK/runs.log, so the rig and the
#                       watcher can tell which engine runs are still going (a card, a verb, a save that outlives
#                       the window)
#   rig_waits FILE WORK puts the rig's waiting functions where FILE holds the line "    // @RIG@"
#   rig_watch WORK      starts the watcher: every 50 ms, how many of runs.log's lines it read and how many of those
#                       runs are alive, in WORK/live; rig_unwatch ends it
#   rig_ended WORK      returns once every run the bench started has ended: the record is read then
#
# The functions the rig gets: pause(ms, then) waits ms and no more; later(ms, then) waits ms, then until the window
# is settled, no engine run alive and no card due, two looks in a row; whenUp(then) starts the bench once the window
# is up, its first card read and nothing in flight, 2.5 s at the least. Each wait ends after 2 minutes on the clock,
# and says so: a fixed wait passed on a quiet machine and failed on a busy one (round 53's final check, at a load of 9
# to 16).
# BENCH_ENGINE_DELAY=<seconds> makes every engine run that much slower: the test that a bench waits for the window.

rig_engine() {
  local work=$1
  mv "$work/cfg/plugin/bin/vitruvian" "$work/cfg/plugin/bin/vitruvian-engine"
  printf '#!/usr/bin/env bash\necho "$$" >>%q\nsleep "${BENCH_ENGINE_DELAY:-0}"\nexec /usr/bin/bash "$(dirname "${BASH_SOURCE[0]}")/vitruvian-engine" "$@"\n' \
    "$work/runs.log" >"$work/cfg/plugin/bin/vitruvian"
  chmod +x "$work/cfg/plugin/bin/vitruvian"
  : >"$work/runs.log"
  printf '0 0\n' >"$work/live"
}

rig_waits() {
  local file=$1 work=$2
  grep -q '^    // @RIG@$' "$file" || { echo "bench-rig: $file has no // @RIG@ line" >&2; return 1; }
  /usr/bin/python3 -I -B - "$file" "$work" <<'PY'
import sys

path, work = sys.argv[1], sys.argv[2]
WAITS = r'''    // ---- waiting on the window, never on the clock (tools/bench-rig.sh)
    property var rigFiles: null
    // the timer goes once then() is back: a step that clicks with a delay turns the event loop inside this handler, and
    // a timer destroyed before it was deleted there, under its own signal (Quickshell crashed, SIGSEGV)
    function pause(ms, then) { var t = Qt.createQmlObject("import QtQuick; Timer {}", rig); t.interval = ms; t.triggered.connect(function () { then(); t.destroy(); }); t.start(); }
    // the engine runs still going: each notes its process id in runs.log, and the watcher writes how many of the lines
    // it has read are runs still alive ("<lines read> <alive>"); a run newer than its last look counts as alive
    function liveRuns() {
        if (!rig.rigFiles) {
            var view = function (name) { return Qt.createQmlObject('import Quickshell.Io; FileView { blockLoading: true; path: "@WORK@/' + name + '" }', rig); };
            rig.rigFiles = { runs: view("runs.log"), live: view("live") };
        }
        rig.rigFiles.runs.reload(); rig.rigFiles.runs.waitForJob();
        rig.rigFiles.live.reload(); rig.rigFiles.live.waitForJob();
        var lines = rig.rigFiles.runs.text().split("\n").filter(function (l) { return /^[0-9]+$/.test(l); }).length;
        var seen = rig.rigFiles.live.text().split(" ");
        var read = Number(seen[0]), alive = Number(seen[1]);
        return isNaN(read) || isNaN(alive) ? 1 : alive + Math.max(0, lines - read);
    }
    // nothing in flight: no card due or running, no verb, no engine run alive
    function settled() {
        for (var i = 0; i < panel.data.length; i++) { var d = panel.data[i]; if (d && d.busy !== undefined && d.refresh !== undefined && d.busy) return false; }
        return rig.liveRuns() === 0;
    }
    function whenSettled(then) {
        var deadline = Date.now() + 120000, held = 0;
        function look() {
            held = rig.settled() ? held + 1 : 0;
            if (held >= 2) { then(); return; }
            if (Date.now() > deadline) { console.log("BENCH miss=wait settled"); then(); return; }
            rig.pause(100, look);
        }
        look();
    }
    function later(ms, then) { rig.pause(ms, function () { rig.whenSettled(then); }); }
    function whenUp(then) {
        var deadline = Date.now() + 120000;
        function look() {
            for (var i = 0; i < panel.data.length; i++) if (panel.data[i] && panel.data[i].title === "Vitruvian") rig.win = panel.data[i];
            if (rig.win && panel.card && rig.settled()) { rig.whenSettled(then); return; }
            if (Date.now() > deadline) { console.log("BENCH error=no window"); Qt.quit(); return; }
            rig.pause(100, look);
        }
        // 2.5 s at the least, as the journeys start (D461): a view lays its rows out over a few turns of its own
        rig.pause(2500, look);
    }
'''
with open(path, encoding="utf-8") as f:
    text = f.read()
with open(path, "w", encoding="utf-8") as f:
    f.write(text.replace("    // @RIG@\n", WAITS.replace("@WORK@", work), 1))
PY
}

rig_watch() {
  local work=$1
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
  rig_watcher=$!
}

rig_unwatch() {
  kill "$rig_watcher" 2>/dev/null || true
  wait "$rig_watcher" 2>/dev/null || true
}

rig_ended() {
  local work=$1 pid
  for pid in $(sort -u "$work/runs.log"); do
    for _ in $(seq 1200); do
      [[ -e /proc/$pid && $(cut -d' ' -f3 "/proc/$pid/stat" 2>/dev/null) != Z ]] || break
      sleep 0.1
    done
  done
}
