"""Any other zip, opened safely (round 26, D239): unpacked into a private scratch folder within limits, then sorted
into an export Vitruvian reads itself, documents and data for the agent, or nothing it tracks. The scratch folder sits
in the data folder's unpacked/, where the agent already reads, and is deleted when the job that reads it ends."""

import os
import posixpath
import re
import shutil
import stat
import tempfile
import zipfile
import zlib

from . import identity, store

# a zip's scratch folders sit in the data folder's unpacked/, named zip-<8 characters> (store.delete_all knows both)
FOLDER = store.UNPACKED
SCRATCH_NAME = store.SCRATCH

PREFIX = "zip-"
# what a zip may unpack to: past any of these it is refused whole, before or while it unpacks
MAX_TOTAL = 1024**3
MAX_ENTRY = 200 * 1024**2
MAX_FILES = 2000
# a file packed this many times smaller than it unpacks, past a megabyte, is a zip bomb
MAX_RATIO = 1000
CHUNK = 1024**2
# a document the agent reads (as Add a document), data from a product Vitruvian doesn't know (read with code), and
# a zip one level down
DOCS = (".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".txt", ".md")
DATA = (".csv", ".tsv", ".json", ".xml")
ZIP = ".zip"
# never a document: a Mac's resource forks (__MACOSX/, ._name) and an agent's own instruction files, which an agent
# reading the folder would take as orders (round 28, review D4, D9)
# and Vitruvian's own files, which an agent would take for its request or its rules (round 30, M10, M11: "CLAUDE.md."
# and "_CLAUDE.md" were cleaned into CLAUDE.md, CLAUDE.local.md was not on the list); read on the name as it lands too
SKIPPED = re.compile(
    r"(?:^|/)(?:__MACOSX/|\._)|(?:^|/)(?:CLAUDE|AGENTS?|GEMINI|CODEX|QWEN|CRUSH)(?:\.local)?\.md$"
    r"|(?:^|/)(?:vitruvian-rules\.md|SKILL\.md|request\.json|proposal\.json|plan\.json|plan-brief\.json"
    r"|training-profile\.json|fixes\.json|status\.json)$",
    re.IGNORECASE,
)
# why a file a zip held wasn't added, in the words add-many uses for a dropped file (round 30, M13)
UNREAD_KIND = "Vitruvian can't read that file type"
TOO_DEEP = "a zip two levels down isn't opened"
NOT_A_ZIP = "it isn't a whole zip file"
ONE_IMPORT = "one import at a time: add it when this one finishes"
BACKUP_WHY = "a Vitruvian backup: restore it in Records"
# a name as Vitruvian keeps it: letters, digits, spaces and . - _ ( ) only, never more than this
# what opening or reading an odd zip raises: a damaged stream, a name flagged UTF-8 that isn't (a ValueError), a
# "version needed" Python can't read, an encrypted file. Each is a refusal in plain words, never "the engine hit a
# problem" (round 35, D1-6)
ZIP_ERRORS = (
    zipfile.BadZipFile,
    zipfile.LargeZipFile,
    OSError,
    EOFError,
    RuntimeError,
    NotImplementedError,
    zlib.error,
    ValueError,
)
NAME_CHARS = re.compile(r"[^\w .()\-]+", re.UNICODE)
MAX_NAME = 80


class Refused(Exception):
    """A zip Vitruvian won't open; the message says why, in the user's words."""


def safe_name(name, folder=False):
    """A file's name as data, never instructions or a path: letters, digits, spaces and . - _ ( ) only, at most 80
    characters, its extension kept (round 26, review D2); a folder's has none to keep. No ID, phone or email form
    (round 35, E-6; D192)."""
    raw = identity.bounded(str(name or "").replace("\x00", ""))
    # the scrub reads the stem: "Quest_Results_123456789.pdf" lost its ".pdf" with the ID, and a zip of such files was
    # "nothing Vitruvian tracks" (round 38, E-3)
    raw_stem, raw_ext = (raw, "") if folder else os.path.splitext(raw)
    stem = re.sub(r"\s{2,}", " ", NAME_CHARS.sub("_", identity.name_out(raw_stem))).strip(" ._") or "file"
    if folder:
        return stem[:MAX_NAME]
    ext = raw_ext[:9] if re.fullmatch(r"\.[A-Za-z0-9]{1,8}", raw_ext) else ""
    return stem[: MAX_NAME - len(ext)] + ext


class Unpacked:
    """What a zip held: `folder` the scratch folder; `documents` and `data` its files there, relative; `export` the
    path of an export Vitruvian reads itself, and its reader; `ignored` how many files it left; `unread` the (name,
    why) of each one it left that the person should hear of (round 30, M13), never a fork or an agent's file."""

    def __init__(self, folder):
        self.folder = folder
        self.documents = []
        self.data = []
        self.export = None
        self.ignored = 0
        self.unread = []
        # each document's own name, by the "document N" it reaches the agent as: the person still hears it (D1-6)
        self.names = {}
        self.total = 0
        self.count = 0

    @property
    def files(self):
        return self.documents + self.data


def entry_name(info):
    """The entry's name as its zipper wrote it. Without the UTF-8 flag Python reads the bytes as cp437, and a Japanese
    Windows writes cp932, whose second byte may be 0x5C, a backslash, which split "ソフト.pdf" into a folder and a file
    (round 33, D1-13). A backslash that is the second byte of a cp932 character, in a name that reads cleanly as cp932,
    is no separator: the name is that reading. Any other name stays as Python read it."""
    name = info.filename
    if info.flag_bits & 0x800:
        return name
    try:
        raw = info.orig_filename.encode("cp437")
        read = raw.decode("cp932")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name
    return read if read.count("\\") < raw.count(b"\\") else name


def _parts(name):
    """The entry's path as safe parts, or Refused: never absolute, never "..", never outside the folder."""
    text = name.replace("\\", "/")
    # a drive is a letter, a colon and a separator: "A: lipid panel.pdf" is a file's name (round 40, D1-10)
    if text.startswith("/") or re.match(r"^[A-Za-z]:/", text) or "\x00" in text:
        raise Refused("points outside it")
    parts = [p for p in text.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise Refused("points outside it")
    # a folder has no extension: "Results.2026 November" lost its words after the dot (round 30, D2-10)
    return [safe_name(p, folder=True) for p in parts[:-1]] + [safe_name(p) for p in parts[-1:]]


def _check(info, zip_name):
    """Refuses the whole zip for one hostile entry: a link, a path outside it, a file too large, a bomb, a password."""
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise Refused(f"{zip_name} holds a link, so Vitruvian won't open it.")
    try:
        _parts(entry_name(info))
    except Refused:
        raise Refused(f"{zip_name} has a file that points outside it, so Vitruvian won't open it.") from None
    if info.flag_bits & 0x1:
        raise Refused(f"{zip_name} is locked with a password, so Vitruvian can't open it.")
    if info.file_size > MAX_ENTRY:
        raise Refused(f"A file in {zip_name} is too large to open safely (over {MAX_ENTRY // 1024**2} MB).")
    if info.file_size > CHUNK and info.file_size > MAX_RATIO * max(info.compress_size, 1):
        raise Refused(f"{zip_name} unpacks to far more than it holds, so Vitruvian won't open it.")


def _overlapping(path, infos):
    """Entries that share packed bytes, a zip bomb's way past the ratio: each file of a real zip has bytes of its own
    (round 38, D1-9: 1,900 entries naming one 500 KB file wrote 950 MB)."""
    starts = [i.header_offset for i in infos]
    return len(set(starts)) < len(starts) or sum(i.compress_size for i in infos) > os.path.getsize(path)


def _kind(name):
    low = name.lower()
    if low.endswith(DOCS):
        return "documents"
    if low.endswith(DATA):
        return "data"
    if low.endswith(ZIP):
        return "zip"
    return None


def _write(z, info, target, found):
    """Streams one entry out. zipfile reads no more than the size the zip declares for it, which was checked first."""
    os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as out, z.open(info) as raw:
        for chunk in iter(lambda: raw.read(CHUNK), b""):
            found.total += len(chunk)
            out.write(chunk)


def _unpack(path, found, zip_name, depth, readers):
    with zipfile.ZipFile(path) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        for info in z.infolist():
            _check(info, zip_name)
        if _overlapping(path, z.infolist()):
            raise Refused(f"{zip_name} unpacks to far more than it holds, so Vitruvian won't open it.")
        found.count += len(infos)
        if found.count > MAX_FILES:
            raise Refused(f"{zip_name} holds more than {MAX_FILES:,} files, too many to open safely.")
        if sum(i.file_size for i in infos) + found.total > MAX_TOTAL:
            raise Refused(f"{zip_name} is too large to open safely: it unpacks to more than 1 GB.")
        for info in infos:
            _entry(z, info, found, (zip_name, depth, readers))


def _free(target):
    """`target`, or "name (2).pdf" when a name cut to 80 characters is already taken (round 28, review D4)."""
    stem, ext = os.path.splitext(target)
    n = 1
    while os.path.lexists(target):
        n += 1
        target = f"{stem} ({n}){ext}"
    return target


def _entry(z, info, found, where):
    zip_name, depth, readers = where
    name = entry_name(info)
    if SKIPPED.search(name.replace("\\", "/")):
        found.ignored += 1
        return
    parts = _parts(name)
    # an entry named "." names nothing (round 35, D1-6)
    if not parts:
        found.ignored += 1
        return
    rel = posixpath.join(*parts)
    if SKIPPED.search(rel):
        found.ignored += 1
        return
    kind = _kind(rel)
    if kind is None:
        _leave(found, rel, UNREAD_KIND)
        return
    # a zip inside a zip inside a zip is never opened (one level of nesting)
    if kind == "zip" and depth > 0:
        _leave(found, rel, TOO_DEEP)
        return
    # written flat, under a name of its own: a zip's layout spelled any prose into the request the agent reads first, a
    # folder name at a time (round 33, D1-3), and its emptied folders, and a nested zip's "<name>.zip.d", stayed in the
    # agent's folder with their sentences (round 40, M19). An export is known by what it holds, never by its name
    target = _free(os.path.join(found.folder, f"entry{_extension(rel)}"))
    _write(z, info, target, found)
    from . import whoop  # an importer reads this module, so it is imported here, not at the top

    # an export is known by what it holds: a zip, or a file of its own, Health Auto Export's JSON, which never goes to
    # the agent whatever its name (round 77)
    reader = next((r for r in readers if r.is_export(target)), None)
    if reader is not None and kind != "zip":
        _found_export(found, rel, target, reader)
        return
    # WHOOP's own files never go to the agent, loose or in a zip inside the zip that no importer reads (round 33, M13)
    if (kind != "zip" and whoop.is_own(target)) or (kind == "zip" and reader is None and whoop.looks_like(target)):
        os.unlink(target)
        _leave(found, rel, whoop.OWN_WHY)
        return
    if kind != "zip":
        # named as dropped files are, "document 3.pdf": a zip's own names spelled sentences into the request the agent
        # reads first (round 38, M16); the person still hears each file left out by its name (unread)
        named = _free(os.path.join(found.folder, f"document {len(found.files) + 1}{_extension(target)}"))
        os.replace(target, named)
        getattr(found, kind).append(os.path.relpath(named, found.folder))
        found.names[os.path.relpath(named, found.folder)] = posixpath.basename(rel)
        return
    if reader is not None:
        _found_export(found, rel, target, reader)
        return
    from . import backup  # as whoop: imported where it is used

    # a backup inside a zip is the whole record: it never goes to the agent, as one added alone doesn't (round 35, D1-5)
    if backup.is_backup(target):
        os.unlink(target)
        _leave(found, rel, BACKUP_WHY)
        return
    try:
        # its own files go under its own name alone, one folder as any file's, never under the outer zip's path
        # (round 35, M9: a nested zip's path spelled four sentences into request.json)
        _unpack(target, found, zip_name, depth + 1, readers)
    except ZIP_ERRORS:
        _leave(found, rel, NOT_A_ZIP)
    finally:
        os.unlink(target)


def _found_export(found, rel, target, reader):
    """The zip's export, read by its importer; a second waits for its own Add, and its copy goes."""
    if found.export:
        os.unlink(target)
        _leave(found, rel, ONE_IMPORT)
        return
    found.export = (target, reader)


def _extension(path):
    """A file's own extension, as safe_name kept it."""
    return os.path.splitext(path)[1][:9]


def _leave(found, rel, why):
    found.ignored += 1
    found.unread.append((posixpath.basename(rel), why))


def unpack(path, readers, parent, stable=False):
    """Unpacks `path` into a private scratch folder in `parent` (`stable`: the job folder, workspace()); Unpacked, or
    Refused (the folder then already gone)."""
    zip_name = safe_name(os.path.basename(path))
    folder = workspace(parent, stable)
    found = Unpacked(folder)
    try:
        _unpack(path, found, zip_name, 0, readers)
    except Refused:
        tidy(folder, parent)
        raise
    except ZIP_ERRORS:
        tidy(folder, parent)
        raise Refused(f"Vitruvian could not open {zip_name}: it isn't a whole zip file.") from None
    return found


def gathered(paths, parent, stable=False):
    """Several dropped documents copied into a scratch folder (`stable`: the job folder, workspace()), as one document
    for the agent (round 26), each as "document 1.pdf" and so on: a dropped file's own name, sentence-shaped or not,
    never reaches the agent; the record keeps the names (jobs.NAME_FILE, round 37, R24-D2)."""
    found = Unpacked(workspace(parent, stable))
    for path in paths:
        name = safe_name(os.path.basename(path))
        # an agent's instructions or Vitruvian's own files, dropped beside a document, never reach the agent (M10)
        if SKIPPED.search(name):
            found.ignored += 1
            continue
        target = os.path.join(found.folder, f"document {len(found.files) + 1}{os.path.splitext(name)[1]}")
        shutil.copyfile(path, target)
        os.chmod(target, 0o600)
        kind = "data" if _kind(name) == "data" else "documents"
        getattr(found, kind).append(os.path.basename(target))
    return found


def is_scratch(folder, parent):
    """A scratch folder this module made: directly in `parent`, named by it, this user's, never a link."""
    if not isinstance(folder, str) or not folder or not SCRATCH_NAME.match(os.path.basename(folder)):
        return False
    if os.path.realpath(os.path.dirname(os.path.abspath(folder))) != os.path.realpath(parent):
        return False
    try:
        info = os.lstat(folder)
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()


# every job's agent starts in this one folder, emptied for each job: Claude Code asks "Do you trust this folder?" in a
# folder it hasn't been trusted in and remembers the answer by the folder's path, so a new folder for each job asked on
# every Add and plan (round 40's open question). A scratch folder's name, so a job's end, a sweep and Delete
# everything take it as they take one
AGENT_FOLDER = "zip-agentjob"
# Ask your agent's own stable folder (D528): an agent trusts it once, and no Add or plan ever empties it under an Ask
ASK_FOLDER = "zip-agentask"


def workspace(parent, stable=False, name=AGENT_FOLDER):
    """An empty folder of a job's own, where its agent starts: beside nothing of the record (round 38, M20: every job
    ran in the data folder, beside every earlier document, plan and proposal, and one harness project kept them all).
    `stable`: the one folder `name`, emptied; otherwise a new one."""
    os.makedirs(parent, mode=0o700, exist_ok=True)
    os.chmod(parent, 0o700)
    if not stable:
        return tempfile.mkdtemp(prefix=PREFIX, dir=parent)
    folder = os.path.join(parent, name)
    if os.path.lexists(folder):
        if not is_scratch(folder, parent):
            return tempfile.mkdtemp(prefix=PREFIX, dir=parent)
        shutil.rmtree(folder)
    os.mkdir(folder, 0o700)
    return folder


def tidy(folder, parent):
    """Deletes a scratch folder, and unpacked/ once it is empty; anything else is left alone."""
    if not is_scratch(folder, parent):
        return
    shutil.rmtree(folder, ignore_errors=True)
    try:
        os.rmdir(parent)
    except OSError:
        pass
