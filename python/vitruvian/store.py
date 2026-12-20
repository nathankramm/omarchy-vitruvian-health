"""The data folder: where it is, modes, atomic writes, the index (§5.1, §5.3, §10)."""

import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import stat
import time

from . import clock, dictionary

DEFAULT_REL = os.path.join(".local", "share", "vitruvian")
DIR_MODE = 0o700
FILE_MODE = 0o600
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"

# Everything the engine or an agent may put in the folder; delete-all removes
# exactly these, so a dataPath pointed at a busy folder loses nothing else.
# what an interrupted atomic write of write_bytes leaves: <name>.tmp-<pid>-<8 hex> (round 28, review B8)
OWN_TMP = re.compile(r"^[\w.-]+\.tmp-\d+-[0-9a-f]{8}$")
KNOWN_FILES = (
    "index.jsonl",
    "request.json",
    "request-name.json",
    "proposal.json",
    "fixes.json",
    "plan-brief.json",
    "ask-brief.json",
    "ask-definitions.json",
    "ask.json",
    "setup-change.json",
    "training-profile.json",
    "details.json",
    "plan.json",
    "plan-check.json",
    "status.json",
    "agent-test.json",
    "preferences.json",
    "intake.json",
    "proposal-check.json",
    "held-import.json",
    "checkin-draft.json",
    "notices.json",
    "engine.log",
    "SAMPLE",
    ".lock",
)
# the coach's report an older version wrote (removed in 6ec4b70): Vitruvian's own only by what it wrote in it, so a
# person's own report.md or report.json in the folder stays (round 27, B8)
OLD_REPORTS = {"report.md": b"# Vitruvian report\n", "report.json": b'"report_id"'}


def old_report(path, name):
    """`name` at `path` is a report an older Vitruvian wrote: report.md by its first line, report.json by its id."""
    mark = OLD_REPORTS.get(name)
    if mark is None or os.path.islink(path) or not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
    except OSError:
        return False
    return head.startswith(mark) if name.endswith(".md") else mark in head


# one writer at a time reads and replaces the index or a side file: two at once lost values (round 25, review #7)
LOCK = ".lock"
# inside its folders only the names Vitruvian writes: a document by its sha256, a proposal or an import run by its id, a
# plan by its day, a sample's export by its title; a folder pointed at holds other files too (round 25, review #15)
# a zip's scratch folders, unzip.FOLDER and unzip.SCRATCH_NAME (round 26)
UNPACKED = "unpacked"
# a restore's staging folder (backup.py): Vitruvian's own, so Delete everything removes it
RESTORING = ".restore"
SCRATCH = re.compile(r"^zip-[a-z0-9_]{8}$")
KNOWN_DIRS = {
    "docs": re.compile(r"^[0-9a-f]{64}\.[a-z0-9]{1,8}$"),
    "proposals": re.compile(r"^[0-9A-Z]{26}\.json$"),
    "plans": re.compile(r"^\d{4}-\d{2}-\d{2}(?:-\d+)?\.json$"),
    "imports": re.compile(r"^[0-9A-Z]{26}\.json$"),
    "exports": re.compile(r"^Vitruvian (?:plan )?\d{4}-\d{2}-\d{2}(?: \d+)?\.(?:pdf|html)$"),
}


def sync_folder(path):
    """A folder's entries on the disk: what makes a rename in it last."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def own_name(own, entry):
    """One of Vitruvian's names in a folder, or what an interrupted write of one leaves: an Add killed mid-copy left
    a whole document, docs/<sha>.pdf.tmp-<pid>-<hex>, as "1 other file" (round 30, M17)."""
    if own.match(entry):
        return True
    return bool(OWN_TMP.match(entry)) and bool(own.match(entry.rsplit(".tmp-", 1)[0]))


# a word joiner after a hyphen: a path said in a line breaks only after a "/", never inside a name ("my-records"), as
# units.WORD_JOINER keeps a range whole (D185, round 46b). A hyphen before a digit ("2026-11-28") never breaks a line
NAME_HYPHEN = re.compile(r"-(?!\d)")


def shown_path(env, path):
    """A folder as a person reads it: under the home folder from "~" (D187), each name whole on its line."""
    return NAME_HYPHEN.sub("-\u2060", _from_home(env, path))


def _from_home(env, path):
    home = (env.get("HOME") or os.path.expanduser("~")).rstrip(os.sep)
    if home and (path == home or path.startswith(home + os.sep)):
        return "~" + path[len(home) :]
    return path


def chosen(env, data_path=""):
    """The widget's dataPath names a folder of the person's, not Vitruvian's own default (round 29, review E9)."""
    if env.get("VITRUVIAN_HOME") or not data_path:
        return False
    home = env.get("HOME") or os.path.expanduser("~")
    return resolve_home(env, data_path) != os.path.join(home, DEFAULT_REL)


def resolve_home(env, data_path=""):
    """$VITRUVIAN_HOME, else the widget's dataPath, else ~/.local/share/vitruvian."""
    if env.get("VITRUVIAN_HOME"):
        return os.path.abspath(env["VITRUVIAN_HOME"])
    if data_path:
        return os.path.abspath(os.path.expanduser(data_path))
    home = env.get("HOME") or os.path.expanduser("~")
    return os.path.join(home, DEFAULT_REL)


_last_ms = 0
_last_rand = 0


def sha256_of(path):
    """A file's sha256, read a megabyte at a time."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def new_id(now_ms=None):
    """A ULID: 48-bit milliseconds + 80 random bits, monotonic within a process."""
    global _last_ms, _last_rand
    ms = int(time.time() * 1000) if now_ms is None else now_ms
    if ms <= _last_ms:
        ms = _last_ms
        rand = _last_rand + 1
    else:
        rand = secrets.randbits(80)
    _last_ms, _last_rand = ms, rand
    n = (ms << 80) | (rand & ((1 << 80) - 1))
    out = []
    for _ in range(26):
        out.append(CROCKFORD[n & 31])
        n >>= 5
    return "".join(reversed(out))


def _line(raw):
    """One index line as an entry, or None: blank, not UTF-8, not JSON, not an entry, or a value that isn't a finite
    number."""
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(obj, dict) or not obj.get("id"):
        return None
    value = obj.get("value")
    if isinstance(value, float) and not math.isfinite(value):
        return None
    # a value that isn't a number ("80" as text) stopped every view (round 28, review B9): the line is skipped, as a
    # torn one is; a void carries no value of its own
    if "value" in obj and not obj.get("void") and (not isinstance(value, (int, float)) or isinstance(value, bool)):
        return None
    return obj if right_shape(obj) else None


# the fields every view reads as text, and the document as a mapping: one of another shape, a list where a metric goes,
# stopped every view and most saves (round 30, B-5); it is skipped as a torn line is
TEXT_FIELDS = ("metric", "source", "supersedes", "undo", "restore", "proposal", "key", "source_name", "unit", "date")


def right_shape(obj):
    """An entry whose fields have the shapes the views read: a metric and an id as text, a value unless it is a void."""
    if not isinstance(obj.get("id"), str) or not isinstance(obj.get("metric"), str):
        return False
    if not obj.get("void") and "value" not in obj:
        return False
    if any(obj.get(k) is not None and not isinstance(obj[k], str) for k in TEXT_FIELDS):
        return False
    # a day every view reads by: a `recorded` that isn't a time stopped every view (round 35, R30-B-5 recheck)
    if any(obj.get(k) is not None and not _a_day(obj[k]) for k in ("recorded", "date")):
        return False
    if not obj.get("void") and not _possible(obj["metric"], obj["value"]):
        return False
    return obj.get("doc") is None or isinstance(obj["doc"], dict)


def _a_day(text):
    """A date or a stamp, as clock.day_of reads one."""
    if not isinstance(text, str):
        return False
    try:
        clock.day_of(text)
    except ValueError:
        return False
    return True


def _possible(metric, value):
    """No metric whose bounds start above zero is ever zero or less: a height of 0 stopped every view, a divisor
    (round 35, R30-B-5 recheck). A value inside zero and its floor is the record's own, and stays."""
    m = dictionary.get(metric)
    floor = m.get("bounds") if m else None
    low = isinstance(floor, list) and floor and floor[0] > 0
    return not (low and isinstance(value, (int, float)) and value <= 0)


def _mode(path):
    """A file's permission bits, or None when it can't be read."""
    try:
        return stat.S_IMODE(os.stat(path).st_mode)
    except OSError:
        return None


def _owner_only(path):
    """An agent's file made 0600, as the engine's own are: its umask is not ours (§5.1). Only a wrong mode is changed:
    a chmod is a change the window's watch sees, and one on every read made each card ask for the next (round 40, H4).
    False when the file is gone; a chmod refused still fails the verb, which says to check who owns it."""
    if _mode(path) == FILE_MODE:
        return True
    try:
        os.chmod(path, FILE_MODE)
    except FileNotFoundError:
        return False
    return True


class Store:
    def __init__(self, path, chosen=False):
        self.path = path
        # a Data folder the person chose keeps its own mode: only a folder Vitruvian makes, or its own default, is set
        # to 0700 (round 29, review E9)
        self.chosen = chosen

    def p(self, *parts):
        return os.path.join(self.path, *parts)

    def exists(self):
        return os.path.isdir(self.path)

    def has(self, name):
        return os.path.exists(self.p(name))

    # ---- writing (the first write creates the folder) ---------------------

    def ensure(self, sub=None):
        for folder in (self.path, self.p(sub)) if sub else (self.path,):
            made = not os.path.isdir(folder)
            os.makedirs(folder, mode=DIR_MODE, exist_ok=True)
            if made or not self.chosen:
                os.chmod(folder, DIR_MODE)

    def write_bytes(self, name, data):
        """Temp file in the same folder, then os.replace: never a torn file."""
        final = self.p(name)
        self.ensure(os.path.dirname(name) or None)
        tmp = f"{final}.tmp-{os.getpid()}-{secrets.token_hex(4)}"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(tmp, FILE_MODE)
            os.replace(tmp, final)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        # the rename itself is the folder's: until the folder is synced, a power cut can lose it (round 33, B-8)
        sync_folder(os.path.dirname(final))

    def write_json(self, name, obj, sort_keys=True):
        text = json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=sort_keys) + "\n"
        self.write_bytes(name, text.encode("utf-8"))

    @contextlib.contextmanager
    def locked(self):
        """The folder's write lock, held while a file is read and replaced; never taken by a read verb."""
        self.ensure()
        fd = os.open(self.p(LOCK), os.O_RDWR | os.O_CREAT, FILE_MODE)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def update_json(self, name, change):
        """Reads `name`, writes change(what it read) back, under the lock; returns what was written."""
        with self.locked():
            new = change(self.read_json(name))
            self.write_json(name, new)
            return new

    def remove(self, name):
        try:
            os.unlink(self.p(name))
        except FileNotFoundError:
            # gone already: another run removed it after this one looked (round 57, item 22)
            return

    # ---- reading (never creates anything) ---------------------------------

    def read_json(self, name, agent_written=False):
        """None when missing, or gone before it is read: another run removed it after this one looked (round 57,
        item 22); {"__error__": why} when unreadable."""
        path = self.p(name)
        if not os.path.isfile(path) or (agent_written and not _owner_only(path)):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
        except json.JSONDecodeError as e:
            return {"__error__": f"not valid JSON (line {e.lineno}, column {e.colno})"}
        except (OSError, ValueError):
            return {"__error__": "not valid JSON"}

    def mtime(self, name):
        try:
            return os.stat(self.p(name)).st_mtime
        except OSError:
            return None

    # ---- the index (append-only; the whole file is rewritten atomically) ---

    def read_index(self):
        """(entries, bad_line_count). A torn or corrupt line is skipped, never repaired: one that isn't UTF-8 or
        holds a value that isn't a finite number too (round 25, review #19, B5)."""
        path = self.p("index.jsonl")
        if not os.path.isfile(path):
            return [], 0
        entries, bad = [], 0
        with open(path, "rb") as f:
            for raw in f:
                obj = _line(raw)
                if obj is None:
                    bad += raw.strip() != b""
                    continue
                entries.append(obj)
        return entries, bad

    def append_index(self, entries, held=False):
        """`held`: the caller holds the folder's lock already, from its own read of the record (round 30, B-8)."""
        if not entries:
            return
        if held:
            self._append(entries)
            return
        with self.locked():
            self._append(entries)

    def _append(self, entries):
        path = self.p("index.jsonl")
        new = b"".join(
            (json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            for e in entries
        )
        old = b""
        if os.path.isfile(path):
            with open(path, "rb") as f:
                old = f.read()
            if old and not old.endswith(b"\n"):
                old += b"\n"
        self.write_bytes("index.jsonl", old + new)

    # ---- documents ----------------------------------------------------------

    def copy_doc(self, src):
        """docs/<sha256>.<ext>; returns (sha256, relative path)."""
        ext = os.path.splitext(src)[1].lower().lstrip(".")
        with open(src, "rb") as f:
            return self._keep_doc(f.read(), "".join(c for c in ext if c.isalnum())[:8] or "bin")

    def save_text_doc(self, text):
        """A typed note as docs/<sha256>.txt (D138); returns (sha256, relative path)."""
        return self._keep_doc(text.encode("utf-8"), "txt")

    def _keep_doc(self, data, ext):
        sha = hashlib.sha256(data).hexdigest()
        rel = os.path.join("docs", f"{sha}.{ext}")
        if not os.path.exists(self.p(rel)):
            self.write_bytes(rel, data)
        return sha, rel

    # ---- delete everything ----------------------------------------------------

    def remove_old_reports(self):
        """The reports an older version wrote, never a person's own file of that name."""
        removed = 0
        for name in OLD_REPORTS:
            if old_report(self.p(name), name):
                os.unlink(self.p(name))
                removed += 1
        return removed

    def _delete_unpacked(self):
        """unpacked/: a zip's scratch folders, by their own names only (round 26)."""
        folder = self.p(UNPACKED)
        if not os.path.isdir(folder) or os.path.islink(folder):
            return 0
        removed = 0
        for entry in os.listdir(folder):
            path = os.path.join(folder, entry)
            if SCRATCH.match(entry) and os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path)
                removed += 1
        if not os.listdir(folder):
            os.rmdir(folder)
        return removed

    def delete_all(self):
        """Removes only Vitruvian's own files, then the folder if it is empty."""
        if not self.exists():
            return {"removed": 0, "folder_removed": False}
        removed = 0
        for name in KNOWN_FILES:
            if os.path.lexists(self.p(name)):
                os.unlink(self.p(name))
                removed += 1
        removed += self.remove_old_reports()
        for name, own in KNOWN_DIRS.items():
            folder = self.p(name)
            if not os.path.isdir(folder) or os.path.islink(folder):
                continue
            for entry in os.listdir(folder):
                if own_name(own, entry) and os.path.isfile(os.path.join(folder, entry)):
                    os.unlink(os.path.join(folder, entry))
                    removed += 1
            if not os.listdir(folder):
                os.rmdir(folder)
        removed += self._delete_unpacked()
        staging = self.p(RESTORING)
        if os.path.isdir(staging) and not os.path.islink(staging):
            shutil.rmtree(staging)
            removed += 1
        for name in os.listdir(self.path):
            # leftovers of an interrupted atomic write
            if OWN_TMP.match(name) and os.path.isfile(self.p(name)):
                os.unlink(self.p(name))
        folder_removed = False
        if not os.listdir(self.path):
            os.rmdir(self.path)
            folder_removed = True
        return {"removed": removed, "folder_removed": folder_removed}
