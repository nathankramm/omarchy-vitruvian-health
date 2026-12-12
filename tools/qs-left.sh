#!/usr/bin/env bash
# tools/qs-left.sh MARK [--stop]: what a run left running, by MARK, a NAME=value the run gave everything it started: an
# offscreen Quickshell, or a test's stand-in (a browser of tests/fixtures, the holding one's helper, or the local model's
# stand-in server). Prints each one's process id and command; exit 1 when there is one. --stop ends them first. A
# Quickshell that crashes starts itself again, outside the timeout its bench gave it, and runs until someone ends it:
# round 52 left 32 for 11 to 13 hours (R52-5); a stand-in browser and its helper outlived a test the mutant run killed
# outright (round 65). Only a process that carries MARK counts, and a Quickshell only offscreen: never the live shell,
# which has neither, and never a process that is not one of these, whose environment is never read.
set -euo pipefail
[[ $# -ge 1 && $# -le 2 && -n $1 && ${2:---stop} == --stop ]] || { echo "usage: tools/qs-left.sh MARK [--stop]" >&2; exit 2; }
/usr/bin/python3 -I -B - "$1" "${2:-}" <<'PY'
import os
import signal
import sys

mark, stop = sys.argv[1].encode(), sys.argv[2] == "--stop"


def quickshell(comm):
    return comm.startswith(("quickshell", ".quickshell", "qs"))


def stand_in(argv):
    """A browser of tests/fixtures (fake-browser, -holds, -restores), the holding one's helper, whose script names
    HELPER_PROFILE, or tests/standin_models.py serving."""
    head = argv[:3]
    if any("/tests/fixtures/fake-browser" in a for a in head):
        return True
    if os.path.basename(argv[0]) == "bash" and argv[1:2] == ["-c"] and "HELPER_PROFILE" in "".join(argv[2:3]):
        return True
    return any(a.endswith("/tests/standin_models.py") for a in head) and "serve" in argv


left = []
for name in os.listdir("/proc"):
    if not name.isdigit():
        continue
    try:
        with open(f"/proc/{name}/comm", encoding="utf-8", errors="replace") as f:
            comm = f.read().strip()
        with open(f"/proc/{name}/cmdline", "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        if not argv or not (quickshell(comm) or stand_in(argv)):
            continue
        with open(f"/proc/{name}/environ", "rb") as f:
            env = f.read().split(b"\0")
    except OSError:
        continue
    if mark not in env:
        continue
    if quickshell(comm) and b"QT_QPA_PLATFORM=offscreen" in env:
        left.append((int(name), "offscreen Quickshell", " ".join(argv[1:])))
    elif stand_in(argv):
        left.append((int(name), "stand-in", " ".join(argv)))
for pid, what, command in left:
    print(f"{what} left running: pid {pid} {command}")
    if stop:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
sys.exit(1 if left else 0)
PY
