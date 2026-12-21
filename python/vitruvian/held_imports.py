"""Values an import holds for a look (round 29, review #26): Apple Health files every app's HRV as SDNN, and WHOOP,
Oura, Garmin and Polar report RMSSD (D246), so a day another app wrote waits under its import's Records line with D246's
words until ✓ keeps it or ✗ drops it (round 64). The held entries are whole import entries, kept out of the index in
FILE."""

from . import device_words, dictionary, hrv, import_runs, imports, units
from .clock import day_of

FILE = "held-import.json"
# the Review's id: never a proposal's, whose ids are ULIDs
ID = "held-import"
# the device by its kind, never its own name, which is often its owner's (round 79, item 112): "HRV from your iPhone"
LABEL = "HRV from {source}"


def tokened(entry):
    """A held day as it is kept from round 79 on: an earlier version's kept its device's own name, which this file,
    rewritten whole, no longer keeps."""
    name = entry.get("source_name")
    token = device_words.token(name)
    if not isinstance(name, str) or token == name:
        return entry
    key = entry.get("key")
    return {**entry, "source_name": token, "key": imports.tokened(key, name, token) if isinstance(key, str) else key}


def matched(key):
    """A key as held days are matched: by instant and device, whichever version kept it (imports.match_key)."""
    return imports.match_key(key) if isinstance(key, str) else None


# each held day's own number in Review, kept until it is saved or dropped (round 30, B-2)
NUMBER = "held_row"
# a removed run's held days, and the Review's name for them, kept in its own line until Restore or forget (B-6)
PARKED, PARKED_FROM = "held_removed", "held_document"


def rows(store):
    held = store.read_json(FILE)
    entries = [e for e in (held or {}).get("entries") or [] if isinstance(e, dict)] if isinstance(held, dict) else []
    return _numbered([tokened(e) for e in entries])


def _numbered(entries):
    """Each held day keeps the number Review first gave it, so a second click on a row already saved finds nothing,
    never the day that moved up into its place (round 30, B-2). A file written before days had numbers is numbered in
    its order."""
    top = max((_number(e) or 0 for e in entries), default=0)
    out = []
    for e in entries:
        if _number(e) is None:
            top += 1
            e = {**e, NUMBER: top}
        out.append(e)
    return out


def _number(entry):
    n = entry.get(NUMBER)
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None


def as_saved(entry):
    """The entry as the index keeps it: its number is Review's alone."""
    return {k: v for k, v in entry.items() if k != NUMBER}


def document(store):
    held = store.read_json(FILE)
    return str(held.get("document") or "") if isinstance(held, dict) else ""


def add(store, entries, name):
    """Keeps these entries for Review, a later import's replacing an earlier one's of the same key; one the person
    discarded never comes back (round 38, M23: every re-import asked again)."""
    gone = discarded(store)
    out = {matched(k) for k in gone}
    entries = [e for e in entries if matched(e.get("key")) not in out]
    if not entries:
        return
    keys = {matched(e["key"]) for e in entries}
    kept = [e for e in rows(store) if matched(e.get("key")) not in keys]
    store.write_json(
        FILE,
        {"document": name, "entries": _numbered(kept + [as_saved(e) for e in entries]), "discarded": sorted(gone)},
    )


def discarded(store):
    """The keys of the held days the person discarded, each device by its token: an earlier version kept its name,
    which goes when the file is next written."""
    held = store.read_json(FILE)
    keys = held.get("discarded") if isinstance(held, dict) else None
    return {imports.token_key(k) for k in keys if isinstance(k, str)} if isinstance(keys, list) else set()


def _write(store, entries):
    gone = sorted(discarded(store))
    if entries or gone:
        store.write_json(FILE, {"document": document(store) if entries else "", "entries": entries, "discarded": gone})
    else:
        store.remove(FILE)


# an app's HRV Apple Health files as SDNN: the person says which it is (round 38, M23)
RMSSD = "This is RMSSD"


def as_rmssd(entry):
    """A held HRV day saved as the RMSSD it is: its metric and its key say so."""
    key = str(entry.get("key") or "")
    return {**entry, "metric": "hrv_rmssd", "key": key.replace("hrv_sdnn", "hrv_rmssd", 1)}


def approve(store, wanted, rmssd=False):
    """Saves the held days numbered `wanted` (each day's own number, as Review shows it); returns the entries saved.
    Under the lock and the index first: a stop between the two writes leaves a day in both places, and Review hides a
    day the record holds, so it is never in neither (round 30, B-1); one saved already is never saved twice."""
    with store.locked():
        held = rows(store)
        entries, _ = store.read_index()
        saved = {e["id"] for e in entries}
        picked = [e for e in held if e[NUMBER] in wanted]
        new = [{**as_saved(e), "approved_via": "window"} for e in picked if e["id"] not in saved]
        new = [as_rmssd(e) if rmssd and e.get("metric") == "hrv_sdnn" else e for e in new]
        store.append_index(new, held=True)
        _write(store, [e for e in held if e[NUMBER] not in wanted and e["id"] not in saved])
    return new


def park(store, run):
    """Remove of an import run takes its held days out of Review and keeps them with the run's own line, so Restore
    puts them back (round 30, B-6); they go with that line once Restore is no longer offered. A run with no line of its
    own (from before runs had ids) drops them, as before. Returns how many left Review."""
    with store.locked():
        held = rows(store)
        mine = [e for e in held if e.get("import") == run]
        if not mine:
            return 0
        name = import_runs.log_name(run)
        log = store.read_json(name) if import_runs.own_id(run) else None
        if isinstance(log, dict) and "__error__" not in log:
            kept = parked(store, run) + [as_saved(e) for e in mine]
            store.write_json(name, {**log, PARKED: kept, PARKED_FROM: document(store)})
        _write(store, [e for e in held if e.get("import") != run])
    return len(mine)


def parked(store, run):
    log = store.read_json(import_runs.log_name(run)) if import_runs.own_id(run) else None
    return [tokened(e) for e in log.get(PARKED) or [] if isinstance(e, dict)] if isinstance(log, dict) else []


def unpark(store, run, record):
    """Restore puts the run's held days back in Review: each whose day neither the record nor Review holds by now.
    Returns how many came back."""
    with store.locked():
        back = parked(store, run)
        if not back:
            return 0
        taken = {matched(k) for k in record.keys()} | {matched(e.get("key")) for e in rows(store)}
        fresh = [e for e in back if matched(e.get("key")) not in taken]
        name = import_runs.log_name(run)
        log = store.read_json(name)
        if fresh:
            doc = document(store) or str(log.get(PARKED_FROM) or "")
            # the days the person discarded stay discarded (round 40, B-6: Restore rewrote the file without them)
            kept = {"document": doc, "entries": _numbered(rows(store) + fresh), "discarded": sorted(discarded(store))}
            store.write_json(FILE, kept)
        store.write_json(name, {k: v for k, v in log.items() if k not in (PARKED, PARKED_FROM)})
    return len(fresh)


def held(v):
    """The held days, shaped as a document's waiting values (views_add.held), painted under their import's source line,
    or None. A day the record holds already (a Keep stopped before it could rewrite the file) waits no more."""
    saved = {e["id"] for e in v.record.all}
    held = [e for e in rows(v.store) if e["id"] not in saved]
    if not held:
        return None
    out = [_row(v, e[NUMBER], e) for e in held]
    return {
        "id": ID,
        "document": document(v.store),
        # the source line it waits under: the run that brought the first of them
        "source": _source(v, held[0].get("import")),
        "ok": True,
        "error_text": "",
        "notes": "",
        "rows": out,
        # an import's dates are its own and never either way round (round 35, G-1)
        "date_ask": None,
        "keep_all": "Keep all" if len(out) >= 2 else "",
    }


def _source(v, run):
    """The source a run came from, "apple_health" when it isn't known (Apple Health files HRV as SDNN)."""
    found = import_runs.runs(v.record, v.store).get(run) if run else None
    return (found or {}).get("source") or "apple_health"


def drop(store, wanted):
    """The held days numbered `wanted` go, each remembered by its key as Discard remembers them (round 64: ✗ drops one
    day). Returns how many went."""
    with store.locked():
        held = rows(store)
        going = [e for e in held if e[NUMBER] in wanted]
        if not going:
            return 0
        keys = {e["key"] for e in going if isinstance(e.get("key"), str)}
        gone = discarded(store) | keys
        kept = [e for e in held if e[NUMBER] not in wanted]
        if kept:
            store.write_json(FILE, {"document": document(store), "entries": kept, "discarded": sorted(gone)})
        else:
            store.write_json(FILE, {"document": "", "entries": [], "discarded": sorted(gone)})
    return len(going)


def _row(v, n, e):
    m = dictionary.get(e["metric"])
    shown = units.with_unit(units.num(e["value"], 0), m["canonical_unit"])
    return {
        "row": n,
        "name": f"{LABEL.format(source=device_words.of_entry(e))} · {m['label']}",
        "as_written": shown,
        "value": shown,
        "value_as_written": units.num(e["value"], 0),
        "unit_as_written": m["canonical_unit"],
        "converted": "",
        "date": v.date(day_of(e["date"])),
        "lab_range": "",
        "status": "check",
        "status_text": hrv.HELD,
        # ✓ keeps it; its value is the app's own, so there is nothing to correct; or the person says it is RMSSD
        "savable": True,
        "rmssd": RMSSD if e.get("metric") == "hrv_sdnn" else "",
        "fixable": False,
        "date_waits": False,
        "units_text": "",
    }
