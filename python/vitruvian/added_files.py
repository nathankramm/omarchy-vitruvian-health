"""Which files in Downloads Vitruvian already read, and when (round 72, the owner's Add list: an export imported a month
ago still offered Add). From what the record keeps: a document's name and sha256, an import run's zip name, its size
since round 72, and when it started. A file Vitruvian took back out (Remove, Undo) or failed to read is not added."""

import datetime as dt
import os

from . import import_runs, store, unzip
from .clock import day_of
from .record import gone


def documents(record):
    """{(name, sha256): the day it was last added} for each document a live value reads; never a typed note."""
    withdrawn = gone(record.all)
    out = {}
    for e in record.all:
        doc = e.get("doc") if e.get("source") == "document" else None
        if not isinstance(doc, dict) or doc.get("typed") or e.get("void") or e["id"] in withdrawn:
            continue
        if not doc.get("name") or not doc.get("sha256") or not e.get("recorded"):
            continue
        key = (doc["name"], doc["sha256"])
        out[key] = max(out.get(key, day_of(e["recorded"])), day_of(e["recorded"]))
    return out


def imports(record, st):
    """[(zip name, its size or None, when its run started)] for each import run that read its zip and wasn't removed."""
    removed = import_runs.removed_values(record)
    return [
        (log["name"], log.get("size"), log["started"])
        for log in import_runs.read_logs(st)
        if log.get("state") == "done" and log["id"] not in removed and log.get("name") and log.get("started")
    ]


def added_day(path, docs, runs):
    """The day Vitruvian last read this file, or None: an import run of its name and size (one from before sizes were
    kept, of its name, the file unchanged since the run started), or a document of its name and content."""
    name = unzip.safe_name(os.path.basename(path))
    try:
        stat = os.stat(path)
    except OSError:
        return None
    days = [day_of(started) for run_name, size, started in runs if run_name == name and _same(stat, size, started)]
    shas = {sha for doc_name, sha in docs if doc_name == name}
    if shas and store.sha256_of(path) in shas:
        days += [day for (doc_name, sha), day in docs.items() if doc_name == name and sha in shas]
    return max(days) if days else None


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
