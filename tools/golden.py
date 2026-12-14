#!/usr/bin/env python3
"""The golden capture: what a person sees, what a plan says and what the record holds, taken from one tree, and the
difference between two captures (round 54, the distill: a cut that changes any of it is wrong).

    python3 -B tools/golden.py capture OUT [--at COMMIT] [--jobs N] [--part suite|pdf|shots]... [--no-shell]
                                           [--scratch DIR] [MODULE ...]
    python3 -B tools/golden.py diff BEFORE AFTER [--also BEFORE2]... [--fields FILE]

capture copies the tree (the working tree's files, committed or not, or COMMIT's) into a scratch folder, puts a
recorder in place of the copy's bin/vitruvian, and drives the copy three ways:

  suite  every test module, a process each, as tools/parallel_tests.py runs them. The recorder is the same engine in
         the same process; after each run it notes the arguments, the exit code, everything printed (every card, every
         verb's answer, a launch's command with its prompt) and every file of the record's folder, byte for byte (the
         index, the brief, the request an agent reads, a plan, a PDF, a backup). So whatever fixture or journey a test
         drives, an older era's record included, is captured as the test drove it. Each module's verdict is kept too.
  pdf    both PDFs of the samples and of each older era's record, printed by the real browser: every word with its
         place (pdftotext -bbox) and every page as an image (pdftoppm).
  shots  every view test_layout measures, at its sizes, in the dark and the light theme, as PNGs of the real window
         offscreen (tools/journey-bench.sh).

What differs from run to run on one tree is replaced by a name before anything is stored: the scratch folder, a random
folder name, an entry's id, a process id, a moment on today's clock. OUT holds logs of hashes and the texts they name
(blobs/, zlib).

diff compares two captures. Identical, or the only differences are fields a card lost (each named, for
docs/card-contract.md) and the schema's number: exit 0. Anything else is listed, and it exits 1: another verb's
answer, a file of the record, a PDF and a shot are held whole. Two captures of one
tree say how much noise the comparison has: a window reads its card when its timers fall, so a journey's runs
differ a little each time. --also names more captures of BEFORE's tree, and what any of them printed or held is
no difference.

Scratch homes only: a record's folder is read only inside the capture's scratch folder. capture makes that folder
itself, and clears or removes only a folder that holds the proof it wrote there: anything else at that path, a link,
another user's folder or a folder with no proof, stops it before anything is changed. Not shipped.
"""

import fcntl
import hashlib
import json
import os
import re
import sys
import zlib

# the recorder runs once for every engine run of a capture: it leaves what only a capture or a diff needs unloaded
if sys.argv[1:2] != ["record"]:
    import argparse
    import concurrent.futures
    import datetime as dt
    import difflib
    import secrets
    import shutil
    import signal
    import stat
    import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = "/tmp/vitruvian-golden"
PINNED_DAY = "2026-10-30"
SHIPPED = ("qml", "bin", "python", "data", "assets", "agents")
# what a run reads from its environment that changes what it prints
ENV_KEPT = ("VITRUVIAN_TODAY", "VITRUVIAN_NOW", "LANG", "LC_ALL", "LC_MEASUREMENT", "TZ", "VITRUVIAN_TEST_WINDOW")

# ---- what differs from run to run, replaced by a name ------------------------------------------------------------

ULID = re.compile(r"(?<![0-9A-Za-z])[0-9A-HJKMNP-TV-Z]{26}(?![0-9A-Za-z])")
KEY = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{24}(?![0-9A-Za-z])")
# a path as a person reads it has a word joiner after each hyphen no figure follows (store.shown_path), so a name
# never breaks there: a folder and a random name are found with it or without
# the joiner itself, or as JSON writes it where only ASCII is kept
JOINED = r"-(?:\u2060|\\u2060)?"
# tempfile's names (a prefix, then 8 of its letters) and mktemp's (6)
MKDTEMP = re.compile(
    rf"(?<=/)(case{JOINED}|tmp|zip{JOINED}|vitruvian{JOINED}export{JOINED}(?:TAG{JOINED})?|vitruvian{JOINED}[a-z]+{JOINED})"
    r"[a-z0-9_]{8}(?![a-z0-9_])"
)
MKTEMP = re.compile(rf"(vitruvian{JOINED}(?:[a-z]+{JOINED})+|vitruvian-[a-z-]+\.)[A-Za-z0-9]{{6}}(?![A-Za-z0-9])")
# a print's scratch folder carries a tag of its record's folder, itself a random name (verbs_export.folder_tag)
EXPORT_TAG = re.compile(rf"(vitruvian{JOINED}export{JOINED})[0-9a-f]{{12}}(?=-)")
# a test's own folder in its home: tempfile's 8 letters after the test's prefix, or a process id and a moment
OWN_FOLDER = re.compile(rf"(?<=<TMP>/home/)([a-z]+{JOINED})(?:[a-z0-9_]{{8}}|\d+-\d+)(?=[/\"\s\\]|$)")
# an archived proposal keeps its request's id, or none: the scrub that takes ID numbers out of what is kept reads one
# of Vitruvian's own ids in about thirteen, six figures in a row, as one (intake.kept_proposal). Restore puts it back
ARCHIVED_REQUEST = re.compile(r'("request_id": ?")(?:<ID\d+>)?(")')
# and its document's hash, which that scrub leaves only when no six figures of it stand in a row
ARCHIVED_HASH = re.compile(r'("sha256": ?")(?:<HASH\d+>)?(")')
# a hash: of a document's bytes, of a brief, of a zip a test packed that moment. What it is a hash of is compared
# itself, so each is named by its place in the text; a file named for its own bytes says so (BYTES)
HASH = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
BYTES = "<=BYTES>"
UNJOINED = re.compile(r"(?:\u2060|\\u2060)$")
# the hash of an Add's answer key, a random number the agent is handed (verbs_add)
KEY_HASH = re.compile(r'("answer_key_sha256": ?")[0-9a-f]{64}(")')
TMP_NAME = re.compile(r"\.tmp-\d+(-[0-9a-f]{8})?")
PID = re.compile(r'("pid": )\d+')
# a check-in's draft, named by the window: the moment in base 36, a dash, a random number in base 36 (CheckIn.qml)
DRAFT = re.compile(r'(?<=")m[a-z0-9]{7}-[a-z0-9]{1,6}(?=["\\])')
STAMP = re.compile(r"(\d{4}-\d\d-\d\d)[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:[+-]\d\d:?\d\d|Z)?")
TRACE_LINE = re.compile(r'(File "[^"]*", line )\d+')


class Scrub:
    """One text's replacements; an id keeps its name through the text, so two lines that share one still do."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        named = (
            ("GOLDEN_TMP", "<TMP>"),
            ("GOLDEN_TREE", "<TREE>"),
            ("GOLDEN_SCRATCH", "<SCRATCH>"),
            ("GOLDEN_REPO", "<REPO>"),
        )
        self.folders = [
            (re.compile(re.escape(env[key]).replace("\\-", JOINED)), name) for key, name in named if env.get(key)
        ]
        self.days = set(filter(None, (env.get("GOLDEN_DAYS") or "").split(",")))

    def text(self, text):
        for folder, name in self.folders:
            text = folder.sub(name, text)
        ids, keys, drafts, hashes = {}, {}, {}, {}
        text = KEY_HASH.sub(r"\1<KEYHASH>\2", text)
        text = HASH.sub(lambda m: hashes.setdefault(m.group(), f"<HASH{len(hashes) + 1}>"), text)
        text = ULID.sub(lambda m: ids.setdefault(m.group(), f"<ID{len(ids) + 1}>"), text)
        text = KEY.sub(lambda m: keys.setdefault(m.group(), f"<KEY{len(keys) + 1}>"), text)
        text = DRAFT.sub(lambda m: drafts.setdefault(m.group(), f"<DRAFT{len(drafts) + 1}>"), text)
        text = EXPORT_TAG.sub(r"\1TAG", text)
        text = OWN_FOLDER.sub(lambda m: UNJOINED.sub("", m.group(1)) + "XXXXXXXX", text)
        # the joiner before a random name is there or not by the name's first letter: a figure takes none
        text = MKTEMP.sub(lambda m: UNJOINED.sub("", m.group(1)) + "XXXXXX", text)
        text = MKDTEMP.sub(lambda m: UNJOINED.sub("", m.group(1)) + "XXXXXXXX", text)
        text = TMP_NAME.sub(".tmp-N", text)
        text = PID.sub(r"\1<PID>", text)
        text = TRACE_LINE.sub(r"\1N", text)
        text = STAMP.sub(lambda m: "<NOW>" if m.group(1) in self.days else m.group(), text)
        for day in self.days:
            text = text.replace(day, "<TODAY>")
        return text

    def data(self, raw, name=""):
        """A file's bytes: a text's with the replacements, a PDF's less its dates and ids, a zip as its files' names
        and bytes in its order (each file in it carries the moment it was packed), anything else as it is."""
        if raw.startswith(ZIP_LIST.encode()):
            # a zip's list, made when it was stored: each file's hash in it is of that file's bytes, and stays
            return raw
        if raw.startswith(b"PK\x03\x04"):
            packed = self._zip(raw)
            if packed is not None:
                return packed
        if name.endswith(".pdf") and raw.startswith(b"%PDF"):
            raw = re.sub(rb"/(CreationDate|ModDate) ?\(D:[^)]*\)", rb"/\1 ()", raw)
            return re.sub(rb"/ID ?\[ ?<[0-9A-Fa-f]*> ?<[0-9A-Fa-f]*> ?\]", b"/ID []", raw)
        try:
            text = self.text(raw.decode("utf-8"))
        except UnicodeDecodeError:
            return raw
        if "proposals/" in name:
            text = ARCHIVED_HASH.sub(r"\1<HASH?>\2", ARCHIVED_REQUEST.sub(r"\1<ID?>\2", text))
        return text.encode("utf-8")


# a file past this is named by its own hash: nothing in it is replaced, and it is not kept
BIG = 8 * 1024 * 1024


def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


ZIP_LIST = "zip\n"


def _zip_listing(scrub, raw):
    import io
    import zipfile

    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            lines = [
                f"{scrub.text(i.filename)} {i.external_attr >> 16:o} "
                f"{hashlib.sha256(scrub.data(z.read(i), i.filename)).hexdigest()}"
                for i in z.infolist()
            ]
    except Exception:  # noqa: BLE001  (a test's damaged or locked zip is its own bytes)
        return None
    return (ZIP_LIST + "\n".join(lines) + "\n").encode("utf-8")


Scrub._zip = _zip_listing


def put(blobs, raw):
    """Stores bytes once under their hash; the hash."""
    digest = hashlib.sha256(raw).hexdigest()
    path = os.path.join(blobs, digest[:2], digest)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}"
        with open(tmp, "wb") as f:
            f.write(zlib.compress(raw, 6))
        os.replace(tmp, path)
    return digest


def get(capture, digest):
    with open(os.path.join(capture, "blobs", digest[:2], digest), "rb") as f:
        return zlib.decompress(f.read())


# ---- the recorder: bin/vitruvian's place in the copy --------------------------------------------------------------

RECORDER = """#!/usr/bin/env bash
# The golden capture's recorder in the CLI's place (tools/golden.py): the same engine in the same process.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
py=/usr/bin/python3
[[ -x $py ]] || py=python3
export PYTHONDONTWRITEBYTECODE=1
exec "$py" -I -B -X utf8 @GOLDEN@ record "$here/python" "$@"
"""


class Tee:
    """sys.stdout, with a copy of what is written."""

    def __init__(self, real):
        self.real, self.parts = real, []

    def write(self, text):
        self.parts.append(text)
        return self.real.write(text)

    def __getattr__(self, name):
        return getattr(self.real, name)


def record_home(argv, env):
    """The record's folder this run reads, as store.resolve_home names it; None for the default one, which is real."""
    if env.get("VITRUVIAN_HOME"):
        return os.path.abspath(env["VITRUVIAN_HOME"])
    for i, a in enumerate(argv[:-1]):
        if a == "--data" and argv[i + 1]:
            return os.path.abspath(os.path.expanduser(argv[i + 1]))
    return None


def manifest(home, scratch, blobs, scrub):
    """Every folder and file under a scratch record's folder: its kind, mode, name and bytes; None outside scratch."""
    if not home or not scratch:
        return None
    real = os.path.realpath(home)
    if not real.startswith(os.path.realpath(scratch) + os.sep):
        return None
    if not os.path.lexists(home):
        return "absent\n"
    if not os.path.isdir(home):
        return "not a folder\n"
    lines = []
    for folder, names, files in os.walk(home):
        names.sort()
        rel = os.path.relpath(folder, home)
        files += [n for n in names if os.path.islink(os.path.join(folder, n))]
        for name in sorted(files) + [None]:
            path = folder if name is None else os.path.join(folder, name)
            shown = "/" + (rel if name is None else os.path.normpath(os.path.join(rel, name)))
            if name is not None and HASH.search(name) and os.path.isfile(path) and not os.path.islink(path):
                shown = shown.replace(file_hash(path), BYTES)
            shown = scrub.text(shown)
            try:
                info = os.lstat(path)
                mode = f"{info.st_mode & 0o7777:o}"
                if name is None:
                    lines.append(f"d {mode} {shown}")
                elif os.path.islink(path):
                    lines.append(f"l {mode} {shown} -> {scrub.text(os.readlink(path))}")
                elif info.st_size > BIG:
                    lines.append(f"f {mode} {shown} big:{file_hash(path)}")
                else:
                    with open(path, "rb") as f:
                        lines.append(f"f {mode} {shown} {put(blobs, scrub.data(f.read(), shown))}")
            except OSError as e:
                lines.append(f"? {shown} {type(e).__name__}")
    return "\n".join(sorted(lines)) + "\n"


def record(argv):
    """The engine's main on `argv`, noted in GOLDEN_LOG when a capture set one."""
    python, args = argv[0], argv[1:]
    sys.path.insert(0, python)
    from vitruvian.cli import main

    log, blobs = os.environ.get("GOLDEN_LOG"), os.environ.get("GOLDEN_BLOBS")
    if not log or not blobs:
        return main(args)
    env = dict(os.environ)
    tee = sys.stdout = Tee(sys.stdout)
    started_as = os.getpid()
    try:
        code = main(args)
    except SystemExit as e:
        code = e.code
    finally:
        sys.stdout = tee.real
    if os.getpid() != started_as:
        return code
    try:
        note(log, blobs, args, env, code, "".join(tee.parts))
    except OSError as e:
        sys.stderr.write(f"golden: not noted: {e}\n")
    return code


def note(log, blobs, args, env, code, printed):
    scrub = Scrub(env)
    files = manifest(record_home(args, env), env.get("GOLDEN_SCRATCH"), blobs, scrub)
    typed = env.get("VITRUVIAN_ARGS")
    line = {
        "argv": [scrub.text(a) for a in args],
        "typed": None if typed is None else scrub.text(typed),
        "env": {k: scrub.text(env[k]) for k in ENV_KEPT if env.get(k)},
        "exit": code,
        "out": put(blobs, scrub.text(printed).encode("utf-8")),
        "files": None if files is None else put(blobs, files.encode("utf-8")),
    }
    with open(log, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(line, sort_keys=True) + "\n")


# ---- capture ----------------------------------------------------------------------------------------------------


# every file of a copy is as old as the round's first capture: an archive gives its files the commit's time and a
# working tree's have their own, and the Add list says when each fixture in Downloads was changed
TREE_TIME = dt.datetime(2026, 11, 30, 12).timestamp() if sys.argv[1:2] != ["record"] else 0


def same_age(tree):
    for folder, _, files in os.walk(tree):
        for name in files:
            path = os.path.join(folder, name)
            if not os.path.islink(path):
                os.utime(path, (TREE_TIME, TREE_TIME))


def copy_tree(tree, commit):
    """The tree's files in `tree`: COMMIT's, or the working tree's (committed or not, nothing git ignores)."""
    os.makedirs(tree)
    if commit:
        archive = subprocess.run(["git", "-C", ROOT, "archive", commit], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", tree], input=archive, check=True)
        same_age(tree)
        return
    listed = subprocess.run(
        ["git", "-C", ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
    ).stdout
    for name in filter(None, listed.decode("utf-8").split("\0")):
        source = os.path.join(ROOT, name)
        if not os.path.lexists(source):
            continue
        target = os.path.join(tree, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
        # a file's mode as a commit keeps it, 755 or 644, whatever the working tree's own is: a fixture record copied
        # from here carries it into every record a test makes of it
        if not os.path.islink(target):
            os.chmod(target, 0o755 if os.access(source, os.X_OK) else 0o644)
    same_age(tree)


def install_recorder(tree, scratch):
    own = os.path.join(scratch, "golden.py")
    shutil.copy2(os.path.abspath(__file__), own)
    path = os.path.join(tree, "bin", "vitruvian")
    with open(path, "w", encoding="utf-8") as f:
        f.write(RECORDER.replace("@GOLDEN@", own))
    os.chmod(path, 0o755)


def fixed_bench(tree):
    """The copy's journey bench takes its theme from GOLDEN_THEME and its work folder from GOLDEN_WORK: the bench
    itself paints only its fixture themes, and its work folder's random name is painted wherever the record's folder
    is."""
    path = os.path.join(tree, "tools", "journey-bench.sh")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    # each line as a tree may hold it, the newest first: from round 70 the bench takes THEME itself
    swaps = (
        (
            (
                'cp "tests/fixtures/theme-$theme/colors.toml"',
                'cp "tests/fixtures/${GOLDEN_THEME:-theme-$theme}/colors.toml"',
            ),
            ("cp tests/fixtures/theme-dark/colors.toml", 'cp "tests/fixtures/${GOLDEN_THEME:-theme-dark}/colors.toml"'),
        ),
        (
            (
                "work=$(mktemp -d -t vitruvian-journey-XXXXXX)\n",
                'work=${GOLDEN_WORK:-$(mktemp -d -t vitruvian-journey-XXXXXX)}\nmkdir -p "$work"\n',
            ),
        ),
    )
    for forms in swaps:
        held = [(old, new) for old, new in forms if text.count(old) == 1]
        if len(held) != 1:
            sys.exit(f"golden: tools/journey-bench.sh no longer holds {forms[-1][0].strip()!r} once")
        text = text.replace(*held[0])
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


BROWSERS = ("chromium", "google-chrome-stable", "google-chrome", "chromium-browser")
BROWSER_SHIM = """#!/usr/bin/env bash
# The golden capture's browser (tools/golden.py): the real one, its fresh profile told to open a new tab. Under a
# policy that restores the last session (Omarchy's from r8690, recommended) a headless Chromium with a fresh profile
# never ends, and a tree from before the engine's own answer to that could not print here at all.
for arg in "$@"; do
  [[ $arg == --user-data-dir=* ]] || continue
  profile=${arg#--user-data-dir=}/Default
  mkdir -p "$profile"
  [[ -e $profile/Preferences ]] || printf '{"session":{"restore_on_startup":5}}' >"$profile/Preferences"
done
exec @REAL@ "$@"
"""


def browser_shims(scratch):
    """A folder to lead PATH: each browser the engine looks for that this machine has, behind the shim above."""
    folder = os.path.join(scratch, "browser")
    os.makedirs(folder)
    for name in BROWSERS:
        real = shutil.which(name)
        if not real:
            continue
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(BROWSER_SHIM.replace("@REAL@", real))
        os.chmod(path, 0o755)
    return folder


def no_shell_path(scratch):
    """PATH with no Quickshell on it, so every journey skips as it does in CI (tools/check.sh's ci-bin)."""
    out = []
    for i, folder in enumerate(os.environ.get("PATH", "").split(os.pathsep)):
        if not any(os.path.exists(os.path.join(folder, n)) for n in ("quickshell", "qs")):
            out.append(folder)
            continue
        farm = os.path.join(scratch, f"bin-{i}")
        os.makedirs(farm)
        for name in os.listdir(folder):
            if name not in ("quickshell", "qs"):
                os.symlink(os.path.join(folder, name), os.path.join(farm, name))
        out.append(farm)
    return os.pathsep.join(out)


def base_env(out, scratch, tree, log, own):
    """What every driven process gets: its own folders, and where the recorder notes."""
    today = dt.date.today()
    env = dict(os.environ)
    env.pop("VITRUVIAN_ENGINE_ROOT", None)
    env.update(
        {
            "TMPDIR": own,
            "VITRUVIAN_HOME": os.path.join(own, "home"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GOLDEN_LOG": log,
            "GOLDEN_BLOBS": os.path.join(out, "blobs"),
            "GOLDEN_SCRATCH": scratch,
            "GOLDEN_TMP": own,
            "GOLDEN_TREE": tree,
            "GOLDEN_REPO": ROOT,
            "GOLDEN_DAYS": f"{today.isoformat()},{(today + dt.timedelta(days=1)).isoformat()}",
            "PATH": os.path.join(scratch, "browser") + os.pathsep + env.get("PATH", ""),
        }
    )
    return env


def modules(tree, asked):
    tests = os.path.join(tree, "tests")
    names = sorted(n[:-3] for n in os.listdir(tests) if n.startswith("test") and n.endswith(".py"))
    if asked:
        missing = [n for n in asked if n not in names]
        if missing:
            sys.exit(f"golden: no test module {' '.join(missing)}")
        names = list(asked)
    try:
        with open(os.path.join(tests, "durations-shell.json"), encoding="utf-8") as f:
            known = json.load(f)
    except (OSError, ValueError):
        known = {}
    return sorted(names, key=lambda n: (-known.get(n, 1), n))


FAILED_TEST = re.compile(r"^(FAIL|ERROR): (\S+) \((\S+?)\)", re.M)
RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
VERDICT = re.compile(r"^(?:OK|FAILED)(?: \((.*)\))?\s*$", re.M)


def run_module(name, out, scratch, tree, path, timeout):
    """One module's verdict: {ran, skipped, failed: [test ids]}; its runs are in suite/<name>.jsonl."""
    own = os.path.join(scratch, "m", name)
    made = made_folder(own)
    env = base_env(out, scratch, tree, os.path.join(out, "suite", name + ".jsonl"), own)
    if path:
        env["PATH"] = os.path.join(scratch, "browser") + os.pathsep + path
    proc = subprocess.Popen(
        ["/usr/bin/python3", "-B", "-m", "unittest", name],
        cwd=os.path.join(tree, "tests"),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        output, _ = proc.communicate()
        output += f"\ngolden: {name} was still running after {timeout} s and was stopped\n"
    remove_made(own, made)
    ran, said = RAN.findall(output), VERDICT.findall(output)
    skipped = re.search(r"skipped=(\d+)", said[-1]) if said else None
    verdict = {
        "ran": int(ran[-1]) if ran else None,
        "skipped": int(skipped.group(1)) if skipped else 0,
        "failed": sorted(f"{kind} {case}.{test}" for kind, test, case in FAILED_TEST.findall(output)),
        "exit": proc.returncode,
    }
    if verdict["failed"] or proc.returncode != 0:
        with open(os.path.join(out, "suite", name + ".out"), "w", encoding="utf-8") as f:
            f.write(output)
    return name, verdict


def capture_suite(out, scratch, tree, names, jobs, no_shell, timeout):
    os.makedirs(os.path.join(out, "suite"))
    os.makedirs(os.path.join(scratch, "m"))
    path = no_shell_path(scratch) if no_shell else None
    verdicts = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(run_module, n, out, scratch, tree, path, timeout) for n in names]
        for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
            name, verdict = future.result()
            verdicts[name] = verdict
            bad = f" FAILED {len(verdict['failed'])}" if verdict["failed"] or verdict["exit"] else ""
            print(f"{done}/{len(names)} {name}{bad}", flush=True)
    with open(os.path.join(out, "suite", "verdicts.json"), "w", encoding="utf-8") as f:
        json.dump(verdicts, f, indent=0, sort_keys=True)
        f.write("\n")
    failed = sorted(n for n, v in verdicts.items() if v["failed"] or v["exit"])
    print(f"suite: {sum(v['ran'] or 0 for v in verdicts.values())} tests in {len(verdicts)} modules", flush=True)
    if failed:
        print("suite: not passing in the copy (their output is in suite/<module>.out): " + " ".join(failed))


# ---- the samples the PDFs and the shots are made from ---------------------------------------------------------------

SAMPLES = {
    "sample": [],
    "cut": ["--cut"],
    "review": ["--review"],
    "estimate": ["--estimate"],
    "overflow": ["--overflow"],
    "audit": ["--audit"],
}


def engine(tree, env, home, *args, units="us"):
    """One engine run in the copy, pinned as tests/helpers.py pins every run; its JSON."""
    full = dict(env)
    full.update(
        {
            "VITRUVIAN_HOME": home,
            "VITRUVIAN_TODAY": PINNED_DAY,
            "TZ": "America/Chicago",
            "LANG": "en_US.UTF-8",
            "VITRUVIAN_AGENT_FILE": os.path.join(tree, "tests", "fixtures", "agent-claude"),
            "VITRUVIAN_THEME_DIR": os.path.join(tree, "tests", "fixtures", "theme-dark"),
            "VITRUVIAN_DOWNLOADS": os.path.join(tree, "tests", "fixtures", "downloads"),
            "VITRUVIAN_DRY_LAUNCH": "1",
        }
    )
    for name in ("LC_ALL", "LC_MEASUREMENT", "VITRUVIAN_NOW"):
        full.pop(name, None)
    done = subprocess.run(
        [os.path.join(tree, "bin", "vitruvian"), "--units", units, *args],
        capture_output=True,
        text=True,
        env=full,
        timeout=300,
    )
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"ok": False, "error": f"not JSON: {done.stdout[:200]!r} {done.stderr[-400:]!r}"}


def make_samples(tree, env, under, names):
    """{name: folder} of the synthetic samples and each older era's record, as of the pinned day."""
    homes = {}
    tool = os.path.join(tree, "tools", "sample_fixture.py")
    for name in names:
        home = os.path.join(under, name)
        if name in SAMPLES:
            argv = ["/usr/bin/python3", "-B", tool, home, *SAMPLES[name], "--today", PINNED_DAY]
            subprocess.run(argv, check=True, capture_output=True, env=env)
        elif name == "new":
            engine(
                tree, env, home, "checkin-save", '{"source":"onboarding","values":{"height":{"feet":"6","inches":"2"}}}'
            )
            engine(tree, env, home, "details-save", '{"birth_year":"1985"}')
        else:
            shutil.copytree(os.path.join(tree, "tests", "fixtures", "eras", name[len("era-") :]), home)
        homes[name] = home
    return homes


def eras(tree):
    folder = os.path.join(tree, "tests", "fixtures", "eras")
    return ["era-" + n for n in sorted(os.listdir(folder))] if os.path.isdir(folder) else []


# ---- pdf --------------------------------------------------------------------------------------------------------


def capture_pdf(out, scratch, tree, jobs):
    """Both PDFs of every sample and era in both unit systems: each word with its place, each page as an image."""
    target = os.path.join(out, "pdf")
    own = os.path.join(scratch, "pdf")
    os.makedirs(target)
    os.makedirs(own)
    env = base_env(out, scratch, tree, os.path.join(target, "samples.jsonl"), own)
    homes = make_samples(tree, env, own, [*SAMPLES, *eras(tree)])
    runs = [(name, units, verb) for name in homes for units in ("us", "metric") for verb in ("export-pdf", "plan-pdf")]

    def one(run):
        name, units, verb = run
        label = f"{name}-{units}-{verb}"
        home = os.path.join(own, label)
        shutil.copytree(homes[name], home, symlinks=True)
        noted = dict(env, GOLDEN_LOG=os.path.join(target, label + ".jsonl"))
        engine(tree, noted, home, "card", units=units)
        said = engine(tree, noted, home, verb, units=units)
        path = said.get("pdf") if isinstance(said, dict) else None
        if not path or not os.path.isfile(path):
            return label, {"said": Scrub(env).text(json.dumps(said, sort_keys=True))}
        words = subprocess.run(["pdftotext", "-bbox-layout", path, "-"], check=True, capture_output=True).stdout
        words = b"\n".join(line for line in words.split(b"\n") if not line.lstrip().startswith(b"<meta "))
        with open(os.path.join(target, label + ".bbox.html"), "wb") as f:
            f.write(words)
        subprocess.run(["pdftoppm", "-r", "80", "-png", path, os.path.join(target, label)], check=True)
        pages = sorted(n for n in os.listdir(target) if n.startswith(label + "-") and n.endswith(".png"))
        return label, {
            "words": hashlib.sha256(words).hexdigest(),
            "pages": {n: file_hash(os.path.join(target, n)) for n in pages},
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        made = dict(pool.map(one, runs))
    with open(os.path.join(target, "pdf.json"), "w", encoding="utf-8") as f:
        json.dump(made, f, indent=0, sort_keys=True)
        f.write("\n")
    printed = sum(1 for v in made.values() if "words" in v)
    print(f"pdf: {printed} printed, {len(made) - printed} answered with no file", flush=True)


# ---- shots ------------------------------------------------------------------------------------------------------

SHOT = """
        function () {{
            rig.memo.shot = false;
            rig.each(rig.top(), function (it) {{ if (it.cursorVisible === true) it.cursorVisible = false; }});
            var page = rig.win.contentItem.children[0];
            page.grabToImage(function (r) {{ r.saveToFile("{path}"); rig.memo.shot = true; }});
        }},
        {{ until: function () {{ return rig.memo.shot; }} }},
"""


def layout_tables(tree):
    """test_layout's own views and sizes, read from the copy's module, so the shots are of what it measures. The
    values that wait are HELD since round 64, on Records; a tree from before names them REVIEW."""
    script = (
        "import json; import test_layout as t; "
        "held = getattr(t, 'HELD', None) or getattr(t, 'REVIEW', []); "
        "print(json.dumps({'views': t.VIEWS, 'review': held, 'sizes': t.SIZES, 'full': t.FULL_VIEWS}))"
    )
    own = os.path.join(os.path.dirname(tree), "tables")
    os.makedirs(own, exist_ok=True)
    env = dict(os.environ, TMPDIR=own, VITRUVIAN_HOME=os.path.join(own, "home"), PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(
        ["/usr/bin/python3", "-B", "-c", script],
        cwd=os.path.join(tree, "tests"),
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(done.stdout.strip().splitlines()[-1])


def journey_of(views, folder):
    """Each view opened, its own steps taken as test_layout takes them, then the window saved as <folder>/<tag>.png."""
    steps = []
    for tag, view, then in views:
        steps.append(f'function () {{ panel.go("{view}"); }}, 1800,')
        steps.append(then)
        steps.append("400,")
        steps.append(SHOT.format(path=os.path.join(folder, tag + ".png")))
    return "\n".join(steps)


# a status line lasts a minute or two by the clock (an agent's run reads as gone after 60 s, a result leaves after
# 120): a journey of this many views, on a sample made the moment before, ends well inside the first
VIEWS_A_JOURNEY = 4


def capture_shots(out, scratch, tree, jobs):
    target = os.path.join(out, "shots")
    own = os.path.join(scratch, "shots")
    os.makedirs(target)
    os.makedirs(own)
    tables = layout_tables(tree)
    env = base_env(out, scratch, tree, os.path.join(target, "runs.jsonl"), own)
    views = [tuple(v) for v in tables["views"]]
    review = [tuple(v) for v in tables["review"]]
    full = [(v, v, "") for v in tables["full"]]
    sets = []
    for theme in ("theme-dark", "theme-light"):
        for name in ("new", "sample", "audit", "review"):
            for width in (760, 1440):
                visited = views + (review if name == "review" else [])
                sets.append((f"{theme[6:]}-{name}-{width}", name, visited, width, 760, "1", theme))
        for name in ("sample", "audit"):
            for size, width, height, scale in tables["sizes"]:
                label = f"{theme[6:]}-{name}-{size.replace(' ', '-').replace('%', '')}"
                sets.append((label, name, full, width, height, scale, theme))
    runs = []
    for label, name, visited, *rest in sets:
        os.makedirs(os.path.join(target, label))
        for at in range(0, len(visited), VIEWS_A_JOURNEY):
            runs.append((label, at // VIEWS_A_JOURNEY, name, visited[at : at + VIEWS_A_JOURNEY], *rest))

    def one(run):
        label, part, name, visited, width, height, scale, theme = run
        folder = os.path.join(target, label)
        work = os.path.join(own, f"{label}-{part}")
        os.makedirs(work)
        journey = os.path.join(work, "journey.js")
        with open(journey, "w", encoding="utf-8") as f:
            f.write(journey_of(visited, folder))
        full_env = dict(env, QT_SCALE_FACTOR=scale, GOLDEN_THEME=theme, VITRUVIAN_TODAY=PINNED_DAY)
        full_env["GOLDEN_LOG"] = os.path.join(target, f"{label}-{part}.jsonl")
        full_env["TMPDIR"] = os.path.join(work, "tmp")
        # the folder the window paints as the record's: one name for a set's every journey
        full_env["GOLDEN_WORK"] = os.path.join(work, "w", label)
        os.makedirs(full_env["TMPDIR"])
        home = make_samples(tree, full_env, os.path.join(work, "home"), [name])[name]
        argv = [os.path.join(tree, "tools", "journey-bench.sh"), home, "body", journey, str(width), str(height)]
        done = subprocess.run(argv, capture_output=True, text=True, env=full_env)
        said = [line for line in done.stdout.splitlines() if line.startswith(("miss=", "qml_error=", "qml_loop="))]
        missing = [tag for tag, _, _ in visited if not os.path.isfile(os.path.join(folder, tag + ".png"))]
        return label, {"said": said, "missing": missing, "exit": done.returncode}

    made = {label: {"said": [], "missing": [], "exit": 0, "shots": {}} for label, *_ in sets}
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        for done, (label, result) in enumerate(pool.map(one, runs), 1):
            made[label]["said"] += result["said"]
            made[label]["missing"] += result["missing"]
            made[label]["exit"] = made[label]["exit"] or result["exit"]
            bad = " INCOMPLETE" if result["missing"] or result["exit"] else ""
            print(f"shots {done}/{len(runs)} {label}{bad}", flush=True)
    for label, result in made.items():
        folder = os.path.join(target, label)
        result["shots"] = {n: file_hash(os.path.join(folder, n)) for n in sorted(os.listdir(folder))}
    with open(os.path.join(target, "shots.json"), "w", encoding="utf-8") as f:
        json.dump(made, f, indent=0, sort_keys=True)
        f.write("\n")
    print(f"shots: {sum(len(v['shots']) for v in made.values())} in {len(runs)} journeys", flush=True)


# ---- the scratch folder: only ever one this capture made (R61-1) ------------------------------------------------

# A capture clears its scratch folder before it starts and removes it when it ends, so it takes a folder only when
# the folder proves a capture made it. The proof is a file written first thing into a folder the capture has just
# made, 0700: it names that folder by its device, inode and path, so a proof copied into another folder, or a folder
# moved, proves nothing; and it names the run, so a capture's end removes only the folder it made itself. A running
# capture holds its proof locked. Anything else at that path, a link, a file, another user's folder, or a folder with
# no proof, empty or not, stops the capture before anything is changed.
PROOF = ".golden-capture"
MADE_BY = "tools/golden.py capture"
FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def refuse(path, why):
    sys.exit(f"golden: {path} {why}, so the capture stops and changes nothing. Name another --scratch.")


def read_proof(fd):
    """(the proof in the open folder `fd`, or None; whether a running capture holds it)."""
    try:
        own = os.open(PROOF, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
    except OSError:
        return None, False
    try:
        info = os.fstat(own)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            return None, False
        try:
            fcntl.flock(own, fcntl.LOCK_SH | fcntl.LOCK_NB)
            held = False
        except BlockingIOError:
            held = True
        raw = os.read(own, 4096)
    finally:
        os.close(own)
    try:
        proof = json.loads(raw)
    except ValueError:
        return None, held
    return (proof if isinstance(proof, dict) and proof.get("made_by") == MADE_BY else None), held


def proves(proof, fd, path):
    """True when `proof` names the open folder `fd` as made at `path`."""
    info = os.fstat(fd)
    return bool(proof) and [proof.get("path"), proof.get("dev"), proof.get("ino")] == [path, info.st_dev, info.st_ino]


def clear(fd):
    """Everything in the open folder `fd` removed through it, as far as it goes: never what a link in it points to."""
    with os.scandir(fd) as entries:
        found = [(entry.name, entry.is_dir(follow_symlinks=False)) for entry in entries]
    for name, is_dir in found:
        if is_dir:
            shutil.rmtree(name, ignore_errors=True, dir_fd=fd)
            continue
        try:
            os.unlink(name, dir_fd=fd)
        except OSError:
            pass


def made_folder(path):
    """A new folder at `path`, made here: its (device, inode), which remove_made holds it to."""
    os.mkdir(path)
    info = os.lstat(path)
    return info.st_dev, info.st_ino


def remove_made(path, made):
    """The folder at `path` removed only while it is the one made as `made`: emptied through a handle on it, never
    through a link at its end, and taken away only once it is empty. False when it is another, or gone."""
    try:
        fd = os.open(path, FOLDER)
    except OSError:
        return False
    try:
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) != made:
            return False
        clear(fd)
    finally:
        os.close(fd)
    try:
        os.rmdir(path)
    except OSError:
        pass
    return True


class Scratch:
    """The capture's scratch folder, held open from the moment the capture takes it until it drops it."""

    def __init__(self, path):
        self.path = path
        self.run = secrets.token_hex(16)
        self.fd = self.lock = None

    def take(self):
        """The folder made new, or an earlier capture's cleared through the handle its proof was read through; then
        this run's proof, locked until the capture ends."""
        parent, name = os.path.split(self.path)
        if not name:
            refuse(self.path, "is no folder a capture can make")
        os.makedirs(parent, exist_ok=True)
        try:
            found = os.lstat(self.path)
        except FileNotFoundError:
            found = None
        self.fd = self.made() if found is None else self.earlier(found)
        os.fchmod(self.fd, 0o700)
        self.lock = self.prove()

    def made(self):
        try:
            os.mkdir(self.path, 0o700)
        except FileExistsError:
            refuse(self.path, "appeared as the capture made it")
        return os.open(self.path, FOLDER)

    def earlier(self, found):
        """An earlier capture's folder, open and cleared; any other is refused untouched."""
        if stat.S_ISLNK(found.st_mode):
            refuse(self.path, "is a link, and a capture never clears through one")
        if not stat.S_ISDIR(found.st_mode):
            refuse(self.path, "is not a folder")
        if found.st_uid != os.getuid():
            refuse(self.path, "is another user's")
        fd = os.open(self.path, FOLDER)
        proof, held = read_proof(fd)
        if not os.path.samestat(found, os.fstat(fd)) or not proves(proof, fd, self.path):
            os.close(fd)
            refuse(self.path, "holds no proof that a golden capture made it")
        if held:
            os.close(fd)
            refuse(self.path, "is a capture's that is still running")
        clear(fd)
        left = os.listdir(fd)
        if left:
            os.close(fd)
            sys.exit(f"golden: {self.path}, an earlier capture's, could not be cleared: {' '.join(sorted(left))} left")
        return fd

    def prove(self):
        info = os.fstat(self.fd)
        proof = {"made_by": MADE_BY, "path": self.path, "dev": info.st_dev, "ino": info.st_ino, "run": self.run}
        try:
            lock = os.open(PROOF, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.fd)
        except FileExistsError:
            refuse(self.path, "was taken by another capture as this one took it")
        fcntl.flock(lock, fcntl.LOCK_EX)
        os.write(lock, (json.dumps(proof, sort_keys=True) + "\n").encode())
        return lock

    def drop(self):
        """The folder removed while it still holds this run's proof; anything else there is left, and said."""
        try:
            proof, _ = read_proof(self.fd)
            if not proves(proof, self.fd, self.path) or proof.get("run") != self.run:
                print(f"golden: {self.path} no longer holds this capture's proof and is left as it is", flush=True)
                return
            info = os.fstat(self.fd)
            if not remove_made(self.path, (info.st_dev, info.st_ino)):
                print(f"golden: {self.path} is no longer the folder this capture made and is left as it is", flush=True)
        finally:
            os.close(self.fd)
            os.close(self.lock)


# ---- no process left behind -------------------------------------------------------------------------------------


def engine_ends():
    """This repo's own engine's `runs` and `own_runs`: a capture ends what it started the way a print does (D482)."""
    python = os.path.join(ROOT, "python")
    if python not in sys.path:
        sys.path.insert(0, python)
    from vitruvian import own_runs, runs

    return runs, own_runs


def carrying(mark):
    """[(pid, start)] of this user's live processes whose environment holds `mark`, NAME=value: each the process it was
    read from, its start the same before the read and after."""
    runs, _ = engine_ends()
    needle = mark.encode()
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit() or int(name) == os.getpid():
            continue
        start = runs.started(int(name))
        try:
            with open(f"/proc/{name}/environ", "rb") as f:
                held = needle in f.read().split(b"\0")
        except OSError:
            continue
        if held and start is not None and runs.started(int(name)) == start:
            found.append((int(name), start))
    return found


def started_here(scratch):
    """The live processes a capture in `scratch` started: each carries GOLDEN_SCRATCH in its environment."""
    return carrying(f"GOLDEN_SCRATCH={scratch}")


def stop_started(run):
    """Ends what the capture `run` left running, as a print's cleanup ends what it started (D482): each process that
    carries the run's own mark, GOLDEN_RUN, held while it is still the process found with it, with what descends from
    it and what is in a session it leads; asked first, and ended outright only if it still runs a second later. A mark
    is inherited, never taken: nothing a capture didn't start carries a random name it made. How many carried it."""
    _, own_runs = engine_ends()
    found = carrying(f"GOLDEN_RUN={run}")
    own_runs.end(found)
    return len(found)


def capture(args):
    out, scratch = os.path.abspath(args.out), os.path.abspath(args.scratch)
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f"golden: {out} is not empty")
    if started_here(scratch):
        sys.exit(f"golden: a capture is still running in {scratch}")
    held = Scratch(scratch)
    held.take()
    # every process the capture starts inherits its run's mark, and only they are ended at its end
    os.environ["GOLDEN_RUN"] = held.run
    try:
        os.makedirs(os.path.join(out, "blobs"), exist_ok=True)
        tree = os.path.join(scratch, "tree")
        copy_tree(tree, args.at)
        install_recorder(tree, scratch)
        browser_shims(scratch)
        fixed_bench(tree)
        parts = args.part or ["suite", "pdf", "shots"]
        about = {"at": args.at or "the working tree", "parts": parts, "no_shell": args.no_shell}
        about.update({"modules": args.modules, "scratch": scratch})
        about["days"] = base_env(out, scratch, tree, "", "")["GOLDEN_DAYS"]
        about["shipped"] = tree_hash(tree)
        with open(os.path.join(out, "about.json"), "w", encoding="utf-8") as f:
            json.dump(about, f, indent=0, sort_keys=True)
            f.write("\n")
        if "suite" in parts:
            names = modules(tree, args.modules)
            capture_suite(out, scratch, tree, names, args.jobs, args.no_shell, args.timeout)
        if "pdf" in parts:
            capture_pdf(out, scratch, tree, args.jobs)
        if "shots" in parts:
            capture_shots(out, scratch, tree, args.jobs)
    finally:
        left = stop_started(held.run)
        if left:
            print(f"golden: stopped {left} processes the capture left running", flush=True)
        del os.environ["GOLDEN_RUN"]
        held.drop()
        subprocess.run([os.path.join(ROOT, "tools", "qs-cleanup.sh"), scratch], check=False, capture_output=True)
    return 0


def tree_hash(tree):
    """One hash of every shipped file's name and bytes, the recorder's bin/vitruvian aside: the code a capture is of."""
    digest = hashlib.sha256()
    for part in SHIPPED:
        for folder, names, files in os.walk(os.path.join(tree, part)):
            names.sort()
            for name in sorted(files):
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, tree)
                if rel == os.path.join("bin", "vitruvian"):
                    continue
                digest.update(rel.encode() + b"\0" + file_hash(path).encode() + b"\n")
    return digest.hexdigest()


# ---- diff -------------------------------------------------------------------------------------------------------


def json_diff(a, b, path, found):
    """Where two JSON values differ: found = {"removed": set, "added": set, "changed": {path: (a, b)}}. A list's
    places share one name, so a field every row lost is one field."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key in a.keys() - b.keys():
            found["removed"].add(f"{path}.{key}")
        for key in b.keys() - a.keys():
            found["added"].add(f"{path}.{key}")
        for key in a.keys() & b.keys():
            json_diff(a[key], b[key], f"{path}.{key}", found)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for x, y in zip(a, b, strict=True):
            json_diff(x, y, path + "[]", found)
    elif a != b or type(a) is not type(b):
        found["changed"].setdefault(path, (a, b))


def as_json(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return None


class Capture:
    """One capture's runs, each text named again by today's rules as it is read: a capture made before a rule learned
    of one more random name still compares."""

    def __init__(self, folder):
        self.folder = folder
        self.about = about(folder)
        self.named = {}
        self.scrubs = {}

    def scrub(self, where):
        """The rules for one log's texts: the capture's scratch folder, and the log's own folder in it."""
        if where not in self.scrubs:
            part, _, name = where.partition("/")
            scratch = self.about["scratch"]
            own = os.path.join(scratch, "m", name) if part == "suite" else os.path.join(scratch, part)
            env = {"GOLDEN_TMP": own, "GOLDEN_SCRATCH": scratch, "GOLDEN_DAYS": self.about["days"]}
            env["GOLDEN_TREE"] = os.path.join(scratch, "tree")
            self.scrubs[where] = Scrub(env)
        return self.scrubs[where]

    def text(self, digest, where, name=""):
        key = (digest, where, name if "proposals/" in name else "")
        if key not in self.named:
            try:
                raw = get(self.folder, digest)
            except OSError:
                raw = b"not kept: " + digest.encode()
            self.named[key] = self.scrub(where).data(raw, name)
        return self.named[key]

    def run(self, r, where):
        """One run as it is compared: its arguments, exit code, what it printed, and the record's files by name."""
        scrub = self.scrub(where)
        files = None
        if r["files"] is not None:
            files, alike = {}, {}
            for line in get(self.folder, r["files"]).decode().splitlines():
                if not line.startswith("f ") or line.rsplit(" ", 1)[1].startswith("big:"):
                    files[scrub.text(line)] = b""
                    continue
                name, content = line.rsplit(" ", 1)
                named = HASH.search(name)
                # a capture from before files named for their own bytes said so
                if named and self.raw_hash(content) == named.group():
                    name = name.replace(named.group(), BYTES)
                # an id in a name is named apart from every other name's: two archived proposals read alike, and are
                # compared as the pair they are, in the order of their bytes
                name = SAME_ID.sub("<ID>", scrub.text(name))
                alike.setdefault(name, []).append(self.text(content, where, name.split(" ", 2)[-1]))
            files.update({name: b"\n---\n".join(sorted(held)) for name, held in alike.items()})
        return {
            "argv": [scrub.text(a) for a in r["argv"]],
            "typed": None if r["typed"] is None else scrub.text(r["typed"]),
            "env": r["env"],
            "exit": r["exit"],
            "out": self.text(r["out"], where),
            "files": files,
        }

    def raw_hash(self, digest):
        try:
            return hashlib.sha256(get(self.folder, digest)).hexdigest()
        except OSError:
            return ""

    def log(self, part, name):
        where = f"{part}/{name}"
        return [self.run(r, where) for r in read_log(os.path.join(self.folder, part, name + ".jsonl"))]

    def logs(self, part):
        folder = os.path.join(self.folder, part)
        return {n[:-6] for n in os.listdir(folder) if n.endswith(".jsonl")} if os.path.isdir(folder) else set()


SAME_ID = re.compile(r"<ID\d+>")


def run_key(r):
    return json.dumps([r["argv"], r["typed"], r["env"]], sort_keys=True)


def said(r):
    """One name for what a run printed, with its arguments and exit code."""
    return json.dumps([run_key(r), r["exit"], hashlib.sha256(r["out"]).hexdigest()])


def held(r):
    """One name for the state a run left the record in: its files' names and bytes."""
    if r["files"] is None:
        return "outside the capture"
    whole = "".join(f"{name} {hashlib.sha256(r['files'][name]).hexdigest()}\n" for name in sorted(r["files"]))
    return hashlib.sha256(whole.encode()).hexdigest()


class Differ:
    """`before` against `after`. `also` holds more captures of the tree `before` is of: a window reads its card when
    its timers fall, so one tree's journeys differ from run to run in which passing states a card caught. What any
    capture of the old tree printed or held is known; what every one of them did is expected."""

    def __init__(self, before, after, also=()):
        self.before, self.after = Capture(before), Capture(after)
        self.also = [Capture(c) for c in also]
        self.removed = {}
        self.out_of_step = []
        self.problems = []

    def problem(self, where, what):
        self.problems.append(f"{where}: {what}")

    def texts(self, where, raw_a, raw_b, card=False):
        """Two texts that differ: fields a card lost are noted, anything else is a problem."""
        a, b = as_json(raw_a), as_json(raw_b)
        found = None
        if a is not None and b is not None:
            found = {"removed": set(), "added": set(), "changed": {}}
            json_diff(a, b, "", found)
        if found is None:
            a = raw_a.decode("utf-8", "replace").splitlines()
            b = raw_b.decode("utf-8", "replace").splitlines()
            lines = [
                d[:160]
                for d in difflib.unified_diff(a, b, lineterm="", n=0)
                if d[:1] in "+-" and d[:3] not in ("+++", "---")
            ]
            self.problem(where, "text differs: " + " | ".join(lines[:4]))
            return
        for path in sorted(found["removed"]):
            if card:
                self.removed.setdefault(path, where)
            else:
                self.problem(where, f"lost {path}")
        for path in sorted(found["added"]):
            self.problem(where, f"added {path}")
        for path, (a, b) in sorted(found["changed"].items()):
            if card and path == ".schema":
                self.removed.setdefault(f".schema {a} -> {b}", where)
                continue
            self.problem(where, f"{path}: {json.dumps(a)[:90]} -> {json.dumps(b)[:90]}")

    def nearest(self, r, olds):
        """How a new answer differs from the old tree's answer most like it: the paths, for a person to judge."""
        new, best = as_json(r["out"]), None
        for x in olds:
            old = as_json(x["out"])
            if old is None or new is None:
                continue
            found = {"removed": set(), "added": set(), "changed": {}}
            json_diff(old, new, "", found)
            paths = sorted(found["removed"] | found["added"] | set(found["changed"]))
            if best is None or len(paths) < len(best):
                best = paths
        if best is None:
            return " (the old tree gave no answer to this run)" if not olds else ""
        return f": from the old tree's nearest answer it differs in {', '.join(best[:6])}"

    def only_fields_lost(self, x, y):
        """Whether card `y` is card `x` less some fields and with another schema number."""
        a, b = as_json(x["out"]), as_json(y["out"])
        if verb(x["argv"]) != "card" or a is None or b is None:
            return False
        found = {"removed": set(), "added": set(), "changed": {}}
        json_diff(a, b, "", found)
        return not found["added"] and set(found["changed"]) <= {".schema"}

    def run(self, at, x, y):
        if x["exit"] != y["exit"]:
            self.problem(at, f"exit {x['exit']} -> {y['exit']}")
        if x["out"] != y["out"]:
            self.texts(at, x["out"], y["out"], card=verb(x["argv"]) == "card")
        if x["files"] == y["files"]:
            return
        if x["files"] is None or y["files"] is None:
            self.problem(at, "the record's folder is read in one capture only")
            return
        a, b = x["files"], y["files"]
        for name in sorted(a.keys() - b.keys()):
            self.problem(at, f"the record lost {name}")
        for name in sorted(b.keys() - a.keys()):
            self.problem(at, f"the record gained {name}")
        for name in sorted(a.keys() & b.keys()):
            if a[name] != b[name]:
                self.texts(f"{at} {name.split(' ', 2)[-1]}", a[name], b[name])

    def runs(self, where, a, b, others):
        """Two logs of runs. In step, each run against its own; a run that differs is no difference when another
        capture of the old tree printed and held the same. Out of step, what was printed and what the record held,
        each as a set, against every capture of the old tree."""
        olds = [a, *others]
        known_said = {said(r) for log in olds for r in log}
        known_held = {held(r) for log in olds for r in log}
        if [run_key(r) for r in a] == [run_key(r) for r in b]:
            for n, (x, y) in enumerate(zip(a, b, strict=True), 1):
                if (x["exit"], x["out"], x["files"]) == (y["exit"], y["out"], y["files"]):
                    continue
                if said(y) in known_said and held(y) in known_held:
                    continue
                self.run(f"{where} run {n} {' '.join(x['argv'])[:80]}", x, y)
            return
        self.out_of_step.append(where)
        after_said, after_held = {said(r) for r in b}, {held(r) for r in b}
        always_said = set.intersection(*({said(r) for r in log} for log in olds))
        always_held = set.intersection(*({held(r) for r in log} for log in olds))
        old_by_key, new_by_key = {}, {}
        for r in (r for log in olds for r in log):
            old_by_key.setdefault(run_key(r), []).append(r)
        for r in b:
            new_by_key.setdefault(run_key(r), []).append(r)
        seen = set()
        for r in b:
            if said(r) in known_said or said(r) in seen:
                continue
            seen.add(said(r))
            at = f"{where} {' '.join(r['argv'])[:80]}"
            # a card the old tree printed with more fields is that card
            was = next((x for x in old_by_key.get(run_key(r), []) if self.only_fields_lost(x, r)), None)
            if was is None:
                self.problem(at, "printed only after" + self.nearest(r, old_by_key.get(run_key(r), [])))
            else:
                self.run(at, {**was, "files": None}, {**r, "files": None})
        for r in a:
            if said(r) not in always_said or said(r) in after_said or said(r) in seen:
                continue
            seen.add(said(r))
            if not any(self.only_fields_lost(r, t) for t in new_by_key.get(run_key(r), [])):
                self.problem(f"{where} {' '.join(r['argv'])[:80]}", "printed only before")
        for gone in sorted(always_held - after_held)[:5]:
            self.problem(where, f"a state of the record only before ({gone[:12]})")
        for new in sorted(after_held - known_held)[:5]:
            self.problem(where, f"a state of the record only after ({new[:12]})")

    def logs(self, part):
        names = sorted(self.before.logs(part) | self.after.logs(part))
        for name in names:
            others = [c.log(part, name) for c in self.also]
            self.runs(f"{part}/{name}", self.before.log(part, name), self.after.log(part, name), others)
        return len(names)

    def table(self, part, name):
        """A part's table of hashes (verdicts.json, pdf.json, shots.json): every leaf that differs from the old
        tree's in every capture of it."""

        def read(capture):
            try:
                with open(os.path.join(capture.folder, part, name), encoding="utf-8") as f:
                    return json.load(f)
            except OSError:
                return None

        a, b = read(self.before), read(self.after)
        if a is None or b is None:
            if (a is None) != (b is None):
                self.problem(part, "in one capture only")
            return 0
        found = {"removed": set(), "added": set(), "changed": {}}
        json_diff(a, b, "", found)
        for other in filter(None, map(read, self.also)):
            again = {"removed": set(), "added": set(), "changed": {}}
            json_diff(other, b, "", again)
            for kind in found:
                found[kind] = (
                    {p: v for p, v in found[kind].items() if p in again[kind]}
                    if kind == "changed"
                    else found[kind] & again[kind]
                )
        for path in sorted(found["removed"]):
            self.problem(part, f"only before: {path}")
        for path in sorted(found["added"]):
            self.problem(part, f"only after: {path}")
        for path, (x, y) in sorted(found["changed"].items()):
            self.problem(part, f"{path}: {json.dumps(x)[:70]} -> {json.dumps(y)[:70]}")
        return len(a)


def about(capture):
    """Where and when a capture was made; one from before it said so used the usual scratch folder, that day."""
    path = os.path.join(capture, "about.json")
    with open(path, encoding="utf-8") as f:
        found = json.load(f)
    made = dt.date.fromtimestamp(os.path.getmtime(path))
    found.setdefault("scratch", SCRATCH)
    found.setdefault("days", f"{made.isoformat()},{(made + dt.timedelta(days=1)).isoformat()}")
    return found


def verb(argv):
    """The verb of a run's arguments, past --data and --units and their values."""
    rest = list(argv)
    while len(rest) >= 2 and rest[0] in ("--data", "--units"):
        rest = rest[2:]
    return rest[0] if rest else ""


def read_log(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except OSError:
        return []


def diff(args):
    d = Differ(os.path.abspath(args.before), os.path.abspath(args.after), [os.path.abspath(c) for c in args.also])
    modules_seen = d.logs("suite")
    d.table("suite", "verdicts.json")
    d.logs("pdf")
    pdfs = d.table("pdf", "pdf.json")
    d.logs("shots")
    shots = d.table("shots", "shots.json")
    print(f"compared: {modules_seen} modules' runs, {pdfs} PDFs, {shots} sets of shots")
    if d.out_of_step:
        print(f"{len(d.out_of_step)} logs out of step, compared as sets: " + " ".join(d.out_of_step))
    if d.removed:
        print(f"\ncard fields lost ({len(d.removed)}), each with the first place it was seen:")
        for path in sorted(d.removed):
            print(f"  {path}    ({d.removed[path]})")
    if args.fields:
        with open(args.fields, "w", encoding="utf-8") as f:
            f.write("".join(path + "\n" for path in sorted(d.removed)))
    if d.problems:
        print(f"\nDIFFERENT: {len(d.problems)} differences")
        for line in d.problems[: args.show]:
            print("  " + line)
        if len(d.problems) > args.show:
            print(f"  ... and {len(d.problems) - args.show} more")
        return 1
    print("\nIDENTICAL" + (" but the fields listed" if d.removed else ""))
    return 0


def main(argv):
    if argv[:1] == ["record"]:
        return record(argv[1:])
    parser = argparse.ArgumentParser(prog="golden.py")
    sub = parser.add_subparsers(dest="verb", required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("out")
    cap.add_argument("--at", help="this commit's tree, not the working tree's")
    cap.add_argument("--jobs", type=int, default=8)
    cap.add_argument("--part", action="append", choices=("suite", "pdf", "shots"))
    cap.add_argument("--no-shell", action="store_true", help="no Quickshell on PATH: every journey skips")
    cap.add_argument("--scratch", default=SCRATCH, help="a folder the capture makes, or an earlier capture made")
    cap.add_argument("--timeout", type=int, default=3000, help="seconds one module may run")
    cap.add_argument("modules", nargs="*")
    dif = sub.add_parser("diff")
    dif.add_argument("before")
    dif.add_argument("after")
    dif.add_argument("--also", action="append", default=[], help="one more capture of BEFORE's tree: its noise")
    dif.add_argument("--fields", help="write the lost fields here, a line each")
    dif.add_argument("--show", type=int, default=60)
    args = parser.parse_args(argv)
    return capture(args) if args.verb == "capture" else diff(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
