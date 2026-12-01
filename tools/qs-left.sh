#!/usr/bin/env bash
# tools/qs-left.sh MARK [--stop]: the offscreen Quickshells still running whose environment holds MARK, a NAME=value
# a run gave everything it started. Prints each one's process id and config; exit 1 when there is one. --stop ends
# them first. A Quickshell that crashes starts itself again, outside the timeout its bench gave it, and runs until
# someone ends it: round 52 left 32 for 11 to 13 hours (R52-5). Only a process that is offscreen and carries MARK
# counts: never the live shell, which has neither.
set -euo pipefail
[[ $# -ge 1 && $# -le 2 && -n $1 && ${2:---stop} == --stop ]] || { echo "usage: tools/qs-left.sh MARK [--stop]" >&2; exit 2; }
/usr/bin/python3 -I -B - "$1" "${2:-}" <<'PY'
import os
import signal
import sys

mark, stop = sys.argv[1].encode(), sys.argv[2] == "--stop"
left = []
for name in os.listdir("/proc"):
    if not name.isdigit():
        continue
    try:
        with open(f"/proc/{name}/comm", encoding="utf-8", errors="replace") as f:
            comm = f.read().strip()
        if not comm.startswith(("quickshell", ".quickshell", "qs")):
            continue
        with open(f"/proc/{name}/environ", "rb") as f:
            env = f.read().split(b"\0")
        with open(f"/proc/{name}/cmdline", "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
    except OSError:
        continue
    if b"QT_QPA_PLATFORM=offscreen" in env and mark in env:
        left.append((int(name), " ".join(argv[1:])))
for pid, config in left:
    print(f"offscreen Quickshell left running: pid {pid} {config}")
    if stop:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
sys.exit(1 if left else 0)
PY
