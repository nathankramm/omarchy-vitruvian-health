"""Whether a run Vitruvian started is still going (round 23), read from the process table: an agent's terminal that
closed, or an import that was stopped, ends its wait within a minute. Where there is no /proc, nothing can be told,
and every wait stays as long as it was."""

import os
import signal
import tempfile
import time

PROC = "/proc"
# a terminal opens within seconds of the launch: a run with no process a minute on is gone
GONE_SECONDS = 60


def _command_line(pid):
    """The process's command line, b"" when it is gone, another user's or unreadable."""
    folder = os.path.join(PROC, str(pid))
    try:
        if os.stat(folder).st_uid != os.getuid():
            return b""
        with open(os.path.join(folder, "cmdline"), "rb") as f:
            return f.read()
    except OSError:
        return b""


def _environment(pid):
    """The process's environment, one b"NAME=value" a line; [] when it is gone, another user's or unreadable."""
    folder = os.path.join(PROC, str(pid))
    try:
        if os.stat(folder).st_uid != os.getuid():
            return []
        with open(os.path.join(folder, "environ"), "rb") as f:
            return f.read().split(b"\0")
    except OSError:
        return []


def started(pid):
    """When process `pid` started, in clock ticks since boot: with its number it names one run, never a later one given
    the same number. None once it has ended (a zombie has), or when it is another user's or unreadable."""
    folder = os.path.join(PROC, str(pid))
    try:
        if os.stat(folder).st_uid != os.getuid():
            return None
        with open(os.path.join(folder, "stat"), encoding="utf-8", errors="replace") as f:
            fields = f.read().rsplit(")", 1)[1].split()
        return None if fields[0] in ("Z", "X") else int(fields[19])
    except (OSError, IndexError, ValueError):
        return None


def in_folder(folder):
    """This user's processes, other than this one, that work in `folder`: named on their command line, as a browser's
    profile and page are, or given it as their TMPDIR, as its helpers are, which carry nothing else of it."""
    if not os.path.isdir(PROC):
        return []
    mark = os.fsencode(os.path.normpath(folder))
    tmpdir = b"TMPDIR=" + mark
    found = []
    for name in os.listdir(PROC):
        if not name.isdigit() or int(name) == os.getpid():
            continue
        line = _command_line(name)
        if mark + b"/" in line or mark in line.split(b"\0") or tmpdir in _environment(name):
            found.append(int(name))
    return found


def end(pids, wait_seconds=2.0):
    """Each process ended outright, then a wait of at most `wait_seconds` until none of them runs."""
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    deadline = time.monotonic() + wait_seconds
    while any(started(pid) is not None for pid in pids) and time.monotonic() < deadline:
        time.sleep(0.02)


def carried(marker):
    """True while a process of this user carries `marker` in its command line, False when none does, None when the
    process table can't be read here. Omarchy hands an agent its prompt as an argument, so the agent and its
    terminal carry the request's id for exactly as long as the window is open."""
    if not marker or not os.path.isdir(PROC):
        return None
    try:
        names = os.listdir(PROC)
    except OSError:
        return None
    needle = str(marker).encode("utf-8")
    me = str(os.getpid())
    return any(needle in _command_line(n) for n in names if n.isdigit() and n != me)


def running(pid, marker):
    """True while process `pid` is this user's and carries `marker` (so a reused number is not mistaken for it), False
    once it is gone, None when the process table can't be read here."""
    if not os.path.isdir(PROC):
        return None
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    return str(marker).encode("utf-8") in _command_line(pid)


def under(marker):
    """True when a process this one runs under carries `marker` in its command line: a shell an agent opened does, since
    the agent carries its prompt (round 29, review D10). False where there is no /proc."""
    if not marker or not os.path.isdir(PROC):
        return False
    needle = str(marker).encode("utf-8")
    pid, seen = os.getppid(), set()
    while pid > 1 and pid not in seen:
        seen.add(pid)
        if needle in _command_line(pid):
            return True
        pid = _parent(pid)
    return False


# the desktop shell the window runs in: a verb the window starts runs under it, and nothing an agent's shell passes
# (an argument, or setsid -f, which hands the run to init) puts it there (round 38, M17)
SHELL_NAMES = {b"quickshell", b"qs", b".quickshell-wrapped"}
# a test's or a sample's scratch record stands in for the window; the real record never does
TEST_WINDOW = "VITRUVIAN_TEST_WINDOW"


def from_window(env=None):
    """True when this run's process descends from the desktop shell, as the window's own calls do; in a scratch
    record, also when a test says so."""
    env = os.environ if env is None else env
    if env.get(TEST_WINDOW) == "1" and _scratch(env.get("VITRUVIAN_HOME")):
        return True
    if not os.path.isdir(PROC):
        return False
    pid, seen = os.getppid(), set()
    while pid > 1 and pid not in seen:
        seen.add(pid)
        if os.path.basename(_command_line(pid).split(b"\0", 1)[0]) in SHELL_NAMES:
            return True
        pid = _parent(pid)
    return False


def _scratch(home):
    """A record in a temporary folder, never the real one."""
    if not home:
        return False
    real = os.path.realpath(home)
    roots = {os.path.realpath(r) for r in ("/tmp", "/var/tmp", "/dev/shm", tempfile.gettempdir())}
    return any(real.startswith(r + os.sep) for r in roots)


def _parent(pid):
    """The parent's pid from /proc/<pid>/stat, whose second field may hold spaces and parentheses; 0 when unreadable."""
    try:
        with open(os.path.join(PROC, str(pid), "stat"), encoding="utf-8", errors="replace") as f:
            return int(f.read().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        return 0
