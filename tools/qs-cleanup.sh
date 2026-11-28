#!/usr/bin/env bash
# tools/qs-cleanup.sh WORKDIR: take away the Quickshell instance folders an offscreen run under WORKDIR left in the
# session's runtime folder (by-id, and the by-pid links to them). Each run leaves one, and nine thousand of them filled
# /run/user (round 36). Only a folder whose instance.lock names a path under WORKDIR goes: never the live shell's.
set -euo pipefail
[[ $# -eq 1 && -n $1 ]] || exit 0
q=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/quickshell
[[ -d $q/by-id ]] || exit 0
/usr/bin/python3 -I -B - "$q" "$1" <<'PY'
import os, shutil, sys
q, work = sys.argv[1], sys.argv[2].rstrip("/") + "/"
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
