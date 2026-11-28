#!/usr/bin/env bash
# tools/sample-mode.sh on|review|estimate|overflow|off: points the installed widget at a sample folder, or back (D87).
#
#   on        regenerates the sample for today in ~/.local/share/vitruvian-sample and sets dataPath to it
#   review    the same with the pending-review variant
#   estimate  the same without measured body fat (every gap the tape estimate, D108)
#   overflow  the same, taller than the window on every view (D136)
#   off     clears dataPath, so the widget reads the real record again
#
# Dev only (tools/ never ships). Backs up shell.json first, edits only the Vitruvian entry's
# dataPath, and asks the running shell to reload its config; nothing is restarted. The real record
# (~/.local/share/vitruvian) is never read or written: the sample folder is replaced only when it
# holds the SAMPLE marker.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

ID=io.github.nathankramm.vitruvian
CONFIG=$HOME/.config/omarchy/shell.json
SAMPLE=$HOME/.local/share/vitruvian-sample
REAL=$HOME/.local/share/vitruvian
BACKUPS=$HOME/.local/state/vitruvian-sample-mode

fail() {
  echo "sample-mode: $*" >&2
  exit 1
}

mode=${1:-}
[[ $# == 1 && $mode =~ ^(on|review|estimate|overflow|off)$ ]] || fail "usage: tools/sample-mode.sh on|review|estimate|overflow|off"
[[ -s $CONFIG ]] || fail "no $CONFIG"
[[ $(realpath -m "$SAMPLE") != $(realpath -m "$REAL") ]] || fail "the sample folder is the real record"

backup() {
  mkdir -p "$BACKUPS"
  local to
  to=$BACKUPS/shell.json.bak-$(date +%Y%m%d-%H%M%S)
  cp -p "$CONFIG" "$to"
  echo "backed up shell.json to $to"
}

regenerate() {
  if [[ -e $SAMPLE ]]; then
    [[ -f $SAMPLE/SAMPLE ]] || fail "$SAMPLE exists without the SAMPLE marker; not touching it"
    rm -rf -- "$SAMPLE"
  fi
  PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -I -B tools/sample_fixture.py "$SAMPLE" "$@"
}

# Sets or clears the entry's dataPath; prints "changed" or "unchanged". Keeps shell.json's own
# format (sorted keys, two-space indent) and writes it atomically.
set_data_path() {
  /usr/bin/python3 -I - "$CONFIG" "$ID" "$1" <<'PY'
import json, os, sys, tempfile

path, plugin, value = sys.argv[1:]
with open(path, encoding="utf-8") as f:
    config = json.load(f)
entries = [e for side in config["bar"]["layout"].values() for e in side if isinstance(e, dict) and e.get("id") == plugin]
if len(entries) != 1:
    sys.exit(f"sample-mode: expected one {plugin} entry in the bar, found {len(entries)}")
entry = entries[0]
before = entry.get("dataPath", "")
if value:
    entry["dataPath"] = value
else:
    entry.pop("dataPath", None)
if before == value:
    print("unchanged")
    sys.exit(0)
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".shell.json.")
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write(json.dumps(config, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
os.chmod(tmp, os.stat(path).st_mode & 0o777)
os.replace(tmp, path)
print("changed")
PY
}

backup
case $mode in
on) regenerate ;;
review) regenerate --review ;;
estimate) regenerate --estimate ;;
overflow) regenerate --overflow ;;
off) ;;
esac
target=$([[ $mode == off ]] && echo "" || echo "$SAMPLE")
if [[ $(set_data_path "$target") == changed ]]; then
  omarchy-shell -q shell reloadConfig
  echo "dataPath ${target:-cleared (the real record)}; the shell reloaded its config"
else
  echo "dataPath already ${target:-clear}; nothing to reload (the window re-reads the folder when it opens)"
fi
