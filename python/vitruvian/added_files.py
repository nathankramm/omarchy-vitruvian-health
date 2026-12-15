"""Which files in Downloads Vitruvian already read, and when (round 72, the owner's Add list: an export imported a month
ago still offered Add). From what the record keeps: a document's content (its sha256) and name, an import run's zip
name, its size since round 72, and when it started. A file Vitruvian took back out (Remove, Undo) or failed to read is
not added. A record an earlier version made is read the same way (round 73): a WHOOP zip whose files an agent read, as
documents named for them, is added by those files' own content."""

import datetime as dt
import hashlib
import os
import posixpath
import zipfile

from . import import_runs, store, unzip, whoop
from .clock import day_of
from .record import gone

# a document is never larger (verbs_add.MOST_DOC_BYTES): a larger file is hashed only when a document had its name
HASHED_BYTES = 100 * 1024 * 1024
# ", " between the names of files dropped together, as a document's name keeps it
TOGETHER = "_ "


def documents(record):
    """({sha256: the day it was last added}, {the names they were added under}) for each document a live value reads;
    never a typed note."""
    withdrawn = gone(record.all)
    by_sha, names = {}, set()
    for e in record.all:
        doc = e.get("doc") if e.get("source") == "document" else None
        if not isinstance(doc, dict) or doc.get("typed") or e.get("void") or e["id"] in withdrawn:
            continue
        if not doc.get("name") or not doc.get("sha256") or not e.get("recorded"):
            continue
        day = day_of(e["recorded"])
        by_sha[doc["sha256"]] = max(by_sha.get(doc["sha256"], day), day)
        names.add(doc["name"])
    return by_sha, names


def imports(record, st):
    """[(zip name, its size or None, when its run started)] for each import run that read its zip and wasn't removed,
    and for one found inside another zip, that zip by its name and size (round 73)."""
    removed = import_runs.removed_values(record)
    out = []
    for log in import_runs.read_logs(st):
        if log.get("state") != "done" or log["id"] in removed or not log.get("name") or not log.get("started"):
            continue
        out.append((log["name"], log.get("size"), log["started"]))
        within = log.get("within")
        if isinstance(within, dict) and within.get("name") and isinstance(within.get("size"), int):
            out.append((within["name"], within["size"], log["started"]))
    return out


def added_day(path, docs, runs):
    """The day Vitruvian last read this file, or None: an import run of its name and size (one from before sizes were
    kept, of its name, the file unchanged since the run started); a document of its content, whatever its name now
    (round 73: the content alone tells), or one it was dropped with others in; or, for a WHOOP zip, its files read as
    documents (round 73)."""
    name = unzip.safe_name(os.path.basename(path))
    try:
        stat = os.stat(path)
    except OSError:
        return None
    days = [day_of(started) for run_name, size, started in runs if run_name == name and _same(stat, size, started)]
    by_sha, names = docs
    if by_sha and (stat.st_size <= HASHED_BYTES or name in names):
        day = by_sha.get(store.sha256_of(path))
        if day is not None:
            days.append(day)
    days += _dropped_together(path, name, docs)
    days += _files_read(path, docs)
    return max(days) if days else None


def _together(names):
    """[the names] of each document that was several files dropped together: one name joins theirs, ", " kept as "_ "
    (unzip.safe_name), and one sha256 is of their own sha256s in that order (verbs_add._send_dropped)."""
    return [n.split(TOGETHER) for n in names if TOGETHER in n]


def _digest(shas):
    """The sha256 the record keeps for files dropped together, or None when one of them can't be read."""
    if not shas or None in shas:
        return None
    return hashlib.sha256("".join(shas).encode()).hexdigest()


def _dropped_together(path, name, docs):
    """[the day] for a file dropped with others, each of them still beside it by its name and unchanged; else []."""
    by_sha, names = docs
    folder = os.path.dirname(path)
    days = []
    for parts in _together(names):
        if name not in parts:
            continue
        files = [os.path.join(folder, part) for part in parts]
        if all(os.path.isfile(f) and os.path.getsize(f) <= HASHED_BYTES for f in files):
            day = by_sha.get(_digest([store.sha256_of(f) for f in files]))
            days += [day] if day is not None else []
    return days


def _files_read(path, docs):
    """[the day] for a WHOOP zip whose files the import reads went to the agent as documents of their own content,
    each alone or dropped together, as before Vitruvian read WHOOP's export itself; else []."""
    _, names = docs
    together = [parts for parts in _together(names) if set(whoop.NEEDED) & set(parts)]
    if not path.lower().endswith(".zip") or not (names & set(whoop.NEEDED) or together):
        return []
    try:
        with zipfile.ZipFile(path) as z:
            return _whoop_read(z, docs, together)
    except (*unzip.ZIP_ERRORS, OSError):
        return []


def _whoop_read(z, docs, together):
    by_sha, names = docs
    read = whoop.members(z)
    if not read:
        return []
    alone = [by_sha.get(_member_sha(z, info)) if name in names else None for name, info in read.items()]
    days = [max(alone)] if None not in alone else []
    files = _shallowest(z)
    for parts in together:
        if set(read) <= set(parts) and all(part in files for part in parts):
            day = by_sha.get(_digest([_member_sha(z, files[part]) for part in parts]))
            days += [day] if day is not None else []
    return days


def _shallowest(z):
    """{file name: ZipInfo}, the shallowest of each name, as whoop.members finds the files it reads."""
    out = {}
    for info in sorted(z.infolist(), key=lambda i: i.filename.count("/")):
        base = posixpath.basename(info.filename)
        if not info.is_dir() and base not in out:
            out[base] = info
    return out


def _member_sha(z, info):
    """A file's sha256 inside the zip, read a megabyte at a time; None past what a document can be."""
    if info.file_size > HASHED_BYTES:
        return None
    digest = hashlib.sha256()
    with z.open(info) as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _same(stat, size, started):
    """The zip a run read: its size, as the run kept it; or, from before sizes were kept, unchanged since it started."""
    if size is not None:
        return stat.st_size == size
    try:
        began = dt.datetime.fromisoformat(started)
    except (TypeError, ValueError):
        return False
    if began.tzinfo is None:
        return dt.datetime.fromtimestamp(stat.st_mtime) <= began
    return dt.datetime.fromtimestamp(stat.st_mtime, dt.UTC) <= began
