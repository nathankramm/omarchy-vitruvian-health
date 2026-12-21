"""Shared test harness: the temp-folder guard, the engine runner, entry makers.

Every test and engine run uses VITRUVIAN_HOME inside a temporary folder and
PYTHONDONTWRITEBYTECODE=1. Importing this module fails the suite otherwise."""

import hashlib
import itertools
import json
import os
import resource
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(REPO, "tests", "fixtures")
# tools/mutants.py points this at a mutated copy of the engine
ENGINE_ROOT = os.environ.get("VITRUVIAN_ENGINE_ROOT", REPO)
REAL_DATA = os.path.join(os.path.expanduser("~"), ".local", "share", "vitruvian")
TEMP_ROOTS = ("/tmp", "/var/tmp", "/dev/shm")
# root reads and writes past any file's mode, so a test of a file or folder the engine can't open has nothing to test
# as root, as a container may run the suite; GitHub's runner is no root (round 49b, D449)
AS_ROOT = os.geteuid() == 0
PAST_MODES = "run as root, which reads and writes past any file's mode"
# the public repo is this one less what tools/release-leave-out.txt names (D203): a test that reads one
# of those files runs here only
DEV_REPO = os.path.exists(os.path.join(REPO, "tools", "release-leave-out.txt"))
# a synthetic lab report with a text layer, a PDF an agent reads
TEXT_PDF = (
    b"%PDF-1.4\n1 0 obj\n<< /Length 38 >>\nstream\nBT /F1 12 Tf 72 712 Td (LDL 104) Tj ET\nendstream\nendobj\n%%EOF\n"
)


def guard_problem(env):
    """None when env is safe for a test run, else why not."""
    home = env.get("VITRUVIAN_HOME")
    if not home:
        return "VITRUVIAN_HOME is unset (run tests through tools/check.sh or set it to a temp folder)"
    real = os.path.realpath(home)
    if real == os.path.realpath(REAL_DATA) or real.startswith(os.path.realpath(REAL_DATA) + os.sep):
        return "VITRUVIAN_HOME is the real data folder"
    roots = {os.path.realpath(r) for r in TEMP_ROOTS}
    roots.add(os.path.realpath(tempfile.gettempdir()))
    if not any(real.startswith(r + os.sep) for r in roots):
        return f"VITRUVIAN_HOME is not inside a temporary folder: {home}"
    if env.get("PYTHONDONTWRITEBYTECODE") != "1":
        return "PYTHONDONTWRITEBYTECODE is not 1"
    return None


_problem = guard_problem(os.environ)
if _problem:
    raise RuntimeError("test guard: " + _problem)


def no_core_files():
    """Every process a test starts leaves no core file when it crashes: a headless Chromium a test ends on purpose
    aborts, and systemd-coredump kept its core each time (round 72, item 65). The soft limit only: a test may raise it
    again for a child of its own."""
    _, hard = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, hard))


no_core_files()


def _account_home():
    import pwd

    try:
        return pwd.getpwuid(os.getuid()).pw_dir
    except KeyError:
        return os.path.expanduser("~")


# the person's own Downloads and Documents, by the account's home whatever HOME says: no test reads or writes in them.
# Rounds 54 and 55 listed names from the real ~/Downloads (round 56, item 20); this process now stops such a read before
# it happens, and the test that tried errors
ACCOUNT_HOME = _account_home()
PERSONS_FOLDERS = tuple(os.path.realpath(os.path.join(ACCOUNT_HOME, name)) for name in ("Downloads", "Documents"))
# every audited event that reads or writes at a path; a link made to one reads nothing, and a read through it is caught
PATH_EVENTS = frozenset(
    (
        "open",
        "os.listdir",
        "os.scandir",
        "glob.glob",
        "os.mkdir",
        "os.rename",
        "os.remove",
        "os.rmdir",
        "os.truncate",
        "os.chmod",
        "os.utime",
        "shutil.copyfile",
        "shutil.copytree",
        "shutil.rmtree",
        "shutil.move",
    )
)


class PersonsFolderReached(BaseException):
    """A test reached the person's own Downloads or Documents: a BaseException, so the engine's excepts let it by."""


def persons_folder(path):
    """True when `path` is, or is in, the person's own Downloads or Documents, by its name or through a link."""
    try:
        text = os.path.abspath(os.fsdecode(os.fspath(path)))
    except TypeError:
        return False
    return any(p == f or p.startswith(f + os.sep) for p in {text, os.path.realpath(text)} for f in PERSONS_FOLDERS)


def _no_persons_folders(event, args):
    if event in PATH_EVENTS and any(persons_folder(a) for a in args if isinstance(a, (str, bytes, os.PathLike))):
        raise PersonsFolderReached(f"test guard: {event} reached the person's own Downloads or Documents")


sys.addaudithook(_no_persons_folders)

# Omarchy's own commands and the local model's: a test runs their stand-ins only. Round 75's own test called the
# engine with an env that wasn't a dry run's, and the engine asked the real `omarchy models status` once; this process
# now stops such a run before it starts
OMARCHY_BINS = tuple(
    os.path.realpath(os.path.join(root, "bin"))
    for root in (
        os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"),
        os.path.join(ACCOUNT_HOME, ".local", "share", "omarchy"),
    )
)
# each audited event that starts a program: the place of its program and of its env
EXEC_EVENTS = {"subprocess.Popen": (0, 3), "os.exec": (0, 2), "os.posix_spawn": (0, 2)}


class OmarchyReached(BaseException):
    """A test started Omarchy's own command or the local model's: a BaseException, as PersonsFolderReached."""


def _suites_own(path):
    roots = {os.path.realpath(tempfile.gettempdir()), os.path.realpath(os.environ["VITRUVIAN_HOME"])}
    return any(path.startswith(root + os.sep) for root in roots)


def real_program(path):
    """True when `path` is Omarchy's own command, or Omarchy's or the local model's by its name outside the suite's
    temporary folders, where every stand-in is."""
    if not path:
        return False
    if any(path.startswith(folder + os.sep) for folder in OMARCHY_BINS):
        return True
    name = os.path.basename(path)
    return (name.startswith("omarchy") or name == "pi") and not _suites_own(path)


def program(executable, env):
    """The file a run of `executable` starts: by its path, or found on the PATH its env gives it, as exec finds it."""
    try:
        name = os.fsdecode(executable)
    except TypeError:
        return ""
    if os.sep in name:
        return os.path.realpath(name)
    for folder in os.get_exec_path(env):
        found = os.path.join(folder, name)
        if os.path.isfile(found):
            return os.path.realpath(found)
    return ""


def _no_real_omarchy(event, args):
    places = EXEC_EVENTS.get(event)
    if places is None:
        return
    executable, env = args[places[0]], args[places[1]]
    if real_program(program(executable, env)):
        raise OmarchyReached(f"test guard: {event} would start {executable}, not a stand-in")


sys.addaudithook(_no_real_omarchy)

sys.dont_write_bytecode = True
# the suite's own temp root; each test makes its folders inside it
os.makedirs(os.environ["VITRUVIAN_HOME"], mode=0o700, exist_ok=True)
sys.path.insert(0, os.path.join(ENGINE_ROOT, "python"))


def new_home():
    """A fresh folder inside the suite's VITRUVIAN_HOME (not created as the data folder)."""
    os.makedirs(os.environ["VITRUVIAN_HOME"], mode=0o700, exist_ok=True)
    parent = tempfile.mkdtemp(prefix="case-", dir=os.environ["VITRUVIAN_HOME"])
    return os.path.join(parent, "vitruvian")


def answers(values, sites, day="2026-10-30"):
    """The person's answers to a check-in's questions, each for exactly the reading it confirms: its site, readings as
    typed, unit and day (round 42, B1). The day is run's own by default."""
    return [{"site": s, "reading": values[s], "day": day} for s in sites]


def engine_env(home, today="2026-10-30", env=None):
    """What every engine run in the suite is given, whatever the machine running it has: a fixed day and zone, a US
    locale (GitHub's runner is C.UTF-8, whose metric units read 10/14/2026 day first and hold it, D12), the fixtures'
    agent, theme and Downloads, and a launch that only prints (round 49b, D449)."""
    full = dict(os.environ)
    full.update(
        {
            "VITRUVIAN_HOME": home,
            "VITRUVIAN_TODAY": today,
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "America/Chicago",
            "LANG": "en_US.UTF-8",
            "VITRUVIAN_AGENT_FILE": os.path.join(FIXTURES, "agent-claude"),
            "VITRUVIAN_THEME_DIR": os.path.join(FIXTURES, "theme-dark"),
            "VITRUVIAN_DOWNLOADS": os.path.join(FIXTURES, "downloads"),
            "VITRUVIAN_DRY_LAUNCH": "1",
        }
    )
    full.pop("LC_ALL", None)
    full.pop("LC_MEASUREMENT", None)
    # the date order reads LC_TIME before LANG (round 64): the machine's own never leaks into a run
    full.pop("LC_TIME", None)
    full.pop("VITRUVIAN_NOW", None)
    if env:
        full.update(env)
    return full


def run(home, *args, today="2026-10-30", env=None, check=True, raw=False, timeout=120):
    """Runs bin/vitruvian; returns (json, returncode). The suites compare words, so a non-breaking
    space reads as a space and a word joiner as nothing, unless `raw` (D183, D185: tests/test_keep_units.py)."""
    proc = subprocess.run(
        [os.path.join(ENGINE_ROOT, "bin", "vitruvian"), *args],
        capture_output=True,
        text=True,
        env=engine_env(home, today, env),
        timeout=timeout,
    )
    try:
        out = json.loads(proc.stdout if raw else proc.stdout.replace("\u00a0", " ").replace("\u2060", ""))
    except ValueError:
        raise AssertionError(f"not JSON: {proc.stdout!r} {proc.stderr!r}") from None
    if check and proc.returncode not in (0, 1):
        raise AssertionError(f"exit {proc.returncode}: {proc.stderr}{failure_said(home, proc.stdout)}")
    return out, proc.returncode


def failure_said(home, stdout):
    """What a failed verb answered, and the end of the record's engine.log, where its traceback goes: on GitHub a test
    said only "exit 3: ", the log in a folder the runner then removed (round 57, item 22)."""
    path = os.path.join(home, "engine.log")
    logged = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            logged = f.read()[-3000:]
    return f"\nanswered: {stdout.strip()[:600]}\nengine.log: {logged}"


_ids = itertools.count(1)


def write_pdf(path, lines=("LDL 104 mg/dL", "HDL 52 mg/dL"), cmap=False):
    """A synthetic PDF showing these lines (tools/synthetic_pdf.py): Add lists a health report by its own text."""
    with open(path, "wb") as f:
        f.write(_synthetic_pdf().document(list(lines), cmap=cmap))
    return path


def write_scan(path):
    """A synthetic PDF that is one image and shows no text, as a scanner writes it."""
    with open(path, "wb") as f:
        f.write(_synthetic_pdf().scan())
    return path


def _synthetic_pdf():
    tools = os.path.join(REPO, "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import synthetic_pdf

    return synthetic_pdf


def after_plan(home, entries):
    """The entries as recorded a minute after the newest accepted plan, as anything added after it is: the tab holds a
    plan to the brief its record had then (plan_recheck)."""
    import datetime as dt
    import glob

    stamps = []
    for path in glob.glob(os.path.join(home, "plans", "*.json")):
        with open(path, encoding="utf-8") as f:
            stamps.append(json.load(f).get("accepted_at") or "")
    if not stamps:
        return list(entries)
    later = (dt.datetime.fromisoformat(max(stamps)) + dt.timedelta(minutes=1)).isoformat(timespec="seconds")
    return [{**e, "recorded": later} for e in entries]


def entry(metric, value, date, source="checkin", unit=None, **kw):
    units = {"height": "cm", "weight": "kg", "body_fat_pct": "%", "lean_mass": "kg"}
    e = {
        "id": f"01TEST{next(_ids):020d}",
        "recorded": f"{str(date)[:10]}T08:00:00-05:00",
        "metric": metric,
        "value": value,
        "unit": unit or units.get(metric, "cm"),
        "date": str(date),
        "source": source,
        "doc": None,
        "lab_range": None,
        "supersedes": None,
    }
    e.update(kw)
    return e


def mark(name):
    """A device's mark in the record: the record keeps "<its kind>#<mark>", never the device's own name, which is often
    its owner's (round 79, item 112). Computed here, apart from the engine."""
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]


def token(kind, name):
    return f"{kind}#{mark(name)}"


def device(kept, *names):
    """Which of a fixture's device names a kept token stands for; anything else as it is."""
    return {mark(n): n for n in names}.get(str(kept).rpartition("#")[2], kept)


def write_index(home, entries):
    os.makedirs(home, mode=0o700, exist_ok=True)
    os.chmod(home, 0o700)
    path = os.path.join(home, "index.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, sort_keys=True) + "\n")
    os.chmod(path, 0o600)


def drop_all(home, pid, **kw):
    """✗ on every value of a document that waits, which ends it as Review's Discard did (round 64)."""
    card, _ = run(home, "card", **kw)
    rows = [str(r["row"]) for r in (card.get("held") or {}).get("rows", [])]
    return run(home, "drop", pid, *rows, **kw)


def request_name(home):
    """The name the record keeps for the last Add, beside request.json, which never holds it (round 37, R24-D2)."""
    with open(os.path.join(home, "request-name.json"), encoding="utf-8") as f:
        return json.load(f)["name"]


def wait_for(test, timeout=120):
    """True once `test()` is, False after `timeout` seconds of asking: a wait on what the test needs, never a count of
    polls, which a busy machine's slower start outruns (round 52)."""
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if test():
            return True
        time.sleep(0.01)
    return False


def carries(pid, marker):
    """Whether process `pid`'s command line holds `marker` (bytes) yet: until its exec, a child's is its parent's."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return marker in f.read()
    except OSError:
        return False


def waiting_on_lock(path, timeout=120, waiters=1):
    """True once `waiters` processes wait for the flock on `path` (a "->" line of /proc/locks naming its inode each),
    False after `timeout` seconds: a test proves a run waits for the lock by seeing it wait, never by a guess at how
    long it takes to get there on a busy machine (round 52)."""
    import time

    inode = os.stat(path).st_ino
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with open("/proc/locks", encoding="ascii") as f:
            waiting = sum(_waits_on(line.split(), inode) for line in f)
        if waiting >= waiters:
            return True
        time.sleep(0.01)
    return False


def _waits_on(fields, inode):
    return "->" in fields and fields[fields.index("->") + 1] == "FLOCK" and fields[-3].endswith(f":{inode}")
