"""A removed document's archived proposal once Restore is over: its note and labels go, and only what the record needs
stays (round 38, E-8: a partner's report removed by mistake kept her name in every later backup). The values, the
file's name and the label words the record reads stay in index.jsonl, which is append-only."""

import datetime as dt
import os

from .clock import iso
from .import_runs import RESTORE_SECONDS
from .record import gone

FOLDER = "proposals"
# what the record still reads of an archive: what was done, when, and which rows and entries it saved
KEPT = ("action", "at", "rows", "entries")


def _documents(entries, shas=None):
    """The proposal ids of the documents whose stored copy is one of `shas` (any document when None), each with whether
    a value of it still counts."""
    withdrawn = gone(entries)
    found = {}
    for e in entries:
        doc = e.get("doc") if isinstance(e.get("doc"), dict) else {}
        if e.get("source") != "document" or not e.get("proposal"):
            continue
        if shas is not None and doc.get("sha256") not in shas:
            continue
        live = not e.get("void") and e["id"] not in withdrawn
        found[e["proposal"]] = found.get(e["proposal"], False) or live
    return found


def forget(store, shas, now, entries=None):
    """The archives of the documents `shas` were the copies of, each with no value left counting, kept to KEPT; how
    many. `entries`: the record as the caller read it."""
    shas = {sha for sha in shas if sha}
    if not shas:
        return 0
    if entries is None:
        entries, _ = store.read_index()
    return _strip(store, _documents(entries, shas), now)


def sweep(store, now, entries=None):
    """Every removed document's archive once Restore is over, a day after its Remove, kept to KEPT; how many. A zip or
    several dropped files keep no stored copy, so the copy's sweep never reached their note and labels (round 40,
    M5). `entries`: the record as the caller read it."""
    folder = store.p(FOLDER)
    if not os.path.isdir(folder) or not any(n.endswith(".json") for n in os.listdir(folder)):
        return 0
    if entries is None:
        entries, _ = store.read_index()
    over = _restore_over(entries, now)
    return _strip(store, {pid: live for pid, live in _documents(entries).items() if pid in over}, now)


def _restore_over(entries, now):
    """The ids whose newest Remove is a Restore window old or older."""
    newest = {}
    for e in entries:
        stamp = _stamp(e.get("recorded")) if e.get("void") and e.get("undo") else None
        if stamp is not None and (e["undo"] not in newest or stamp > newest[e["undo"]]):
            newest[e["undo"]] = stamp
    return {key for key, made in newest.items() if (_aware(now) - made).total_seconds() >= RESTORE_SECONDS}


def _stamp(text):
    try:
        return _aware(dt.datetime.fromisoformat(str(text)))
    except ValueError:
        return None


def _aware(when):
    """A stamp without an offset read as the machine's own time, so two stamps always compare."""
    return when if when.tzinfo is not None else when.astimezone()


def _strip(store, documents, now):
    """Each archive of `documents` ({proposal id: a value still counts}) with no value left counting, kept to KEPT."""
    stripped = 0
    for pid, live in sorted(documents.items()):
        name = os.path.join(FOLDER, f"{pid}.json")
        archived = store.read_json(name)
        if live or not isinstance(archived, dict) or "__error__" in archived or archived.get("forgotten"):
            continue
        store.write_json(name, {**{k: archived[k] for k in KEPT if k in archived}, "forgotten": iso(now)})
        stripped += 1
    return stripped
