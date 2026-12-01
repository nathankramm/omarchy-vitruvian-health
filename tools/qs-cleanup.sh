#!/usr/bin/env bash
# tools/qs-cleanup.sh WORKDIR: take away the Quickshell instance folders an offscreen run under WORKDIR left in the
# session's runtime folder (by-id, and the by-pid links to them). Each run leaves one, and nine thousand of them filled
# /run/user (round 36). Only a folder whose instance.lock names a path under WORKDIR goes: never the live shell's.
# First it ends an offscreen Quickshell still running on a config under WORKDIR: one that crashed starts itself again
# outside its bench's timeout and runs until someone ends it (round 52 left 32 for half a day, R52-5). It ends it where
# the session has no Quickshell folder too: on GitHub's runner none ever ran, and the cleanup ended nothing (round 56).
set -euo pipefail
[[ $# -eq 1 && -n $1 ]] || exit 0
q=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/quickshell
/usr/bin/python3 -I -B - "$q" "$1" <<'PY'
import os, shutil, signal, sys
q, work = sys.argv[1], sys.argv[2].rstrip("/") + "/"
for name in os.listdir("/proc"):
    if not name.isdigit():
        continue
    try:
        with open(f"/proc/{name}/comm", encoding="utf-8", errors="replace") as f:
            comm = f.read().strip()
        if not comm.startswith(("quickshell", ".quickshell", "qs")):
            continue
        with open(f"/proc/{name}/environ", "rb") as f:
            offscreen = b"QT_QPA_PLATFORM=offscreen" in f.read().split(b"\0")
        with open(f"/proc/{name}/cmdline", "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0")]
    except OSError:
        continue
    if offscreen and any(a.startswith(work) for a in argv):
        try:
            os.kill(int(name), signal.SIGKILL)
        except OSError:
            pass
if not os.path.isdir(os.path.join(q, "by-id")):
    sys.exit(0)
needle = work.encode("utf-16-be")
gone = set()
for name in os.listdir(os.path.join(q, "by-id")):
    folder = os.path.join(q, "by-id", name)
    try:
        with open(os.path.join(folder, "instance.lock"), "rb") as f:
            lock = f.read()
    except OSError:
        continue
    if needle in lock:
        shutil.rmtree(folder, ignore_errors=True)
        gone.add(folder)
pids = os.path.join(q, "by-pid")
for link in os.listdir(pids) if os.path.isdir(pids) else []:
    path = os.path.join(pids, link)
    if os.path.islink(path) and os.path.realpath(path) in gone:
        os.unlink(path)
PY
