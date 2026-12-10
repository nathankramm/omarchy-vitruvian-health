"""The processes a print starts, and only they, ended (round 60, R60-1, D482): each is noted where a later engine run
finds it, by its number and its start, and is ended only while it is still that process, with what descends from it
and what is in the session it leads; never a process that only names a folder or has it as its TMPDIR. Each is asked to
end first (SIGTERM), and ended outright (SIGKILL) only if it still runs after a wait."""

import os
import signal
import time

from . import runs

# a whole headless Chromium, 16 processes, ended on SIGTERM in about 20 ms (round 60, on this project's own machine):
# one still running after fifty times that is stuck the way only SIGKILL ends
TERM_SECONDS = 1.0
# the time a SIGKILL was always given to land on a loaded machine (round 56)
KILL_SECONDS = 2.0
POLL_SECONDS = 0.02


def _stat(pid):
    """(parent, session, start) of this user's process `pid`, a zombie's too: its number goes to no other process until
    it is reaped. None when it is gone, another user's or unreadable."""
    folder = os.path.join(runs.PROC, str(pid))
    try:
        if os.stat(folder).st_uid != os.getuid():
            return None
        with open(os.path.join(folder, "stat"), encoding="utf-8", errors="replace") as f:
            fields = f.read().rsplit(")", 1)[1].split()
        return int(fields[1]), int(fields[3]), int(fields[19])
    except (OSError, IndexError, ValueError):
        return None


def _start(pid):
    stat = _stat(pid)
    return None if stat is None else stat[2]


def note(path, pid):
    """Process `pid`, just started by this engine, noted in `path` by its number and start: (pid, start). None where
    the process table can't be read, and nothing could tell it later."""
    start = _start(pid)
    if start is None:
        return None
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, f"{pid} {start}\n".encode())
    finally:
        os.close(fd)
    return pid, start


def noted(path):
    """Each run noted in `path`, (pid, start); none when there is no such file, as in an older Vitruvian's folder."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        try:
            pid, start = (int(part) for part in line.split())
        except ValueError:
            continue
        # never 0, 1 or a negative number, which a signal reads as a whole group of processes
        if pid > 1:
            found.append((pid, start))
    return found


def _table():
    """This user's processes now: {pid: (parent, session, start)}."""
    try:
        names = os.listdir(runs.PROC)
    except OSError:
        return {}
    table = {}
    for name in names:
        stat = _stat(name) if name.isascii() and name.isdigit() else None
        if stat is not None:
            table[int(name)] = stat
    return table


def _family(noted_runs):
    """{pid: start} of every process a noted run accounts for: the run itself while it is still that process (its
    number and start, a zombie's too), what descends from it by its parent links, and what is in the session it leads.
    A run whose number now names another process accounts for nothing."""
    leaders = {pid for pid, start in noted_runs if _start(pid) == start}
    if not leaders:
        return {}
    table = _table()
    children = {}
    for pid, (parent, _session, _begun) in table.items():
        children.setdefault(parent, []).append(pid)
    todo = [pid for pid, (_parent, session, _begun) in table.items() if pid in leaders or session in leaders]
    found = set()
    while todo:
        pid = todo.pop()
        if pid not in found:
            found.add(pid)
            todo.extend(children.get(pid, ()))
    found.discard(os.getpid())
    return {pid: table[pid][2] for pid in found}


def _hold(pid, start):
    """A pidfd on `pid` while it is still the process that started at `start`, so no later process given its number is
    ever signaled; -1 where the kernel has none, and its start is read again before each signal. None once it isn't."""
    try:
        fd = os.pidfd_open(pid)
    except ProcessLookupError:
        return None
    except (AttributeError, OSError):
        fd = -1
    if _start(pid) == start:
        return fd
    if fd >= 0:
        os.close(fd)
    return None


def _signal(pid, start, fd, sig):
    try:
        if fd >= 0:
            signal.pidfd_send_signal(fd, sig)
        elif _start(pid) == start:
            os.kill(pid, sig)
    except OSError:
        pass


def _running(held):
    return {pid: h for pid, h in held.items() if runs.started(pid) == h[0]}


def _wait(held, seconds):
    """Until none of `held` runs, or `seconds` pass."""
    deadline = time.monotonic() + seconds
    while _running(held) and time.monotonic() < deadline:
        time.sleep(POLL_SECONDS)


def _hold_family(noted_runs, held):
    for pid, start in _family(noted_runs).items():
        if pid not in held:
            fd = _hold(pid, start)
            if fd is not None:
                held[pid] = (start, fd)


def _send(noted_runs, held, sig, seconds):
    """`sig` once to each process the noted runs account for that runs, then a wait until none does or `seconds` pass;
    once all it found have ended, the family is read again, for one a dying run started meanwhile. True when none
    runs."""
    deadline = time.monotonic() + seconds
    sent = set()
    while True:
        _hold_family(noted_runs, held)
        running = _running(held)
        for pid, (start, fd) in running.items():
            if pid not in sent:
                _signal(pid, start, fd, sig)
                sent.add(pid)
        if not running or time.monotonic() >= deadline:
            return not running
        _wait(running, deadline - time.monotonic())


def end(noted_runs):
    """Every process the noted runs account for, ended: asked first, and whatever still runs after TERM_SECONDS ended
    outright, with a wait of at most KILL_SECONDS until none runs."""
    held = {}
    try:
        if not _send(noted_runs, held, signal.SIGTERM, TERM_SECONDS):
            _send(noted_runs, held, signal.SIGKILL, KILL_SECONDS)
    finally:
        for _begun, fd in held.values():
            if fd >= 0:
                os.close(fd)
