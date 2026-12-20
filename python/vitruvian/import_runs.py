"""Each import run as Records lists it, and what its Remove takes out (round 26; supersedes D167's "No Undo for
imports"): a run is one import of one zip, those that added nothing included."""

import datetime as dt
import os
import re

from . import dictionary
from .clock import day_of, time_order
from .record import gone, voided

FOLDER = "imports"
# a run's own line: imports/<run id>.json, its zip's name and counts (store.KNOWN_DIRS)
RUN_FILE = re.compile(r"^[0-9A-Z]{26}\.json$")
NAMES = {
    "apple_health": "Apple Health",
    "health_connect": "Health Connect",
    "whoop": "WHOOP",
    "health_auto_export": "Health Auto Export",
}


def run_of(entry):
    """The run an import's value came from: its `import` id; one from before runs had ids, its source and its
    `recorded` time, which every value of one run shares."""
    return entry.get("import") or f"{entry.get('source')}@{entry.get('recorded')}"


def is_import(entry):
    return entry.get("source") in NAMES and not entry.get("void")


def log_name(run):
    return os.path.join(FOLDER, f"{run}.json")


def write_log(store, run, fields):
    store.write_json(log_name(run), {"format": 1, "id": run, **fields})


def read_logs(store):
    folder = store.p(FOLDER)
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    out = []
    for name in names:
        if not RUN_FILE.match(name):
            continue
        log = store.read_json(os.path.join(FOLDER, name))
        if isinstance(log, dict) and log.get("source") in NAMES and log.get("id") == name[: -len(".json")]:
            out.append(log)
    return out


def values(record, run):
    """Every value this run added that counts now: a value a later run replaced stays replaced."""
    return [e for e in record.entries if is_import(e) and run_of(e) == run]


def brought(record, run):
    """Every value this run brought that no void withdraws, a value a later run replaced included: Remove voids them
    all, so removing the later run never brings this one's back (round 28, review #21)."""
    withdrawn = voided(record.all)
    return [
        e for e in record.all if is_import(e) and run_of(e) == run and not e.get("void") and e["id"] not in withdrawn
    ]


def own_id(run):
    """A run id Vitruvian made: a ULID, whose line is imports/<id>.json; never a path (round 28, review B10)."""
    return isinstance(run, str) and RUN_FILE.match(f"{run}.json") is not None


def known(record, store, run):
    """`run` names an import run: its own line, or a value it brought."""
    return (own_id(run) and store.has(log_name(run))) or any(is_import(e) and run_of(e) == run for e in record.all)


def removed_values(record):
    """{run: [the values its Remove voided]} for each run whose Remove still counts (Restore voids it)."""
    out_of = gone(record.all)
    voided = {}
    for e in record.all:
        if e.get("void") and e.get("source") == "undo" and e["id"] not in out_of:
            voided.setdefault(e.get("undo"), set()).add(e.get("supersedes"))
    out = {}
    for e in record.all:
        if is_import(e) and e["id"] in voided.get(run_of(e), ()):
            out.setdefault(run_of(e), []).append(e)
    return out


def runs(record, store):
    """{run: {source, name, at, state, ever, live}}: every run its line or its values name. `ever` counts the values
    it brought, `live` those that count now."""
    out = {}
    for log in read_logs(store):
        out[log["id"]] = {
            "source": log["source"],
            "name": str(log.get("name") or ""),
            "at": log.get("finished") or log.get("started"),
            "state": log.get("state") or "done",
            "ever": 0,
            "live": [],
        }
    live = {e["id"] for e in record.entries}
    for e in record.all:
        if not is_import(e) or dictionary.get(e.get("metric")) is None:
            continue
        run = out.setdefault(
            run_of(e),
            {"source": e["source"], "name": "", "at": e.get("recorded"), "state": "done", "ever": 0, "live": []},
        )
        run["ever"] += 1
        if e["id"] in live:
            run["live"].append(e)
    return out


def _when(run):
    return (str(run["at"] or "")[:10], time_order(run["at"]))


def _what(run, removed, plural):
    if removed is not None:
        return plural(len(removed), "value")
    if run["state"] == "failed":
        return "Not imported"
    if run["ever"] == 0:
        return "Nothing new"
    return plural(len(run["live"]), "value")


# Restore stays a day after Remove, on any tab and across a closed window, as long as a document's stored copy does
# (round 35, G-2: it ended on leaving Records, unannounced, and the natural next click was Health)
RESTORE_SECONDS = 24 * 60 * 60


def removed_at(record, key):
    """When `key`'s Remove was made (a document's or a run's): its newest void entry's time, or None."""
    times = [e.get("recorded") for e in record.all if e.get("void") and e.get("undo") == key and e.get("recorded")]
    return max(times, key=time_order) if times else None


def restorable(v, key):
    """Restore is still offered for a document or an import run removed under a day ago."""
    when = removed_at(v.record, key)
    if when is None:
        return False
    try:
        made = dt.datetime.fromisoformat(when)
    except ValueError:
        return False
    now = v.now
    if (made.tzinfo is None) != (now.tzinfo is None):
        made, now = made.replace(tzinfo=None), now.replace(tzinfo=None)
    return (now - made).total_seconds() < RESTORE_SECONDS


def run_line(v, run_id, run, removed, plural):
    """One run: date · values that count now · the zip's name, with Remove (D173's flow)."""
    count = plural(len(run["live"]), "value")
    return {
        "date": v.date(day_of(run["at"])) if run["at"] else "",
        "what": _what(run, removed, plural),
        "name": run["name"],
        "proposal": run_id,
        "remove": bool(run["live"]),
        "remove_ask": f"Remove {count}?",
        "removed": removed is not None,
        "restorable": removed is not None and restorable(v, run_id),
    }


def source_lines(v, plural):
    """One line per source, "Apple Health · last import Nov 11", its runs newest first behind Show all; the source
    imported last comes first."""
    every = runs(v.record, v.store)
    removed = {run: es for run, es in removed_values(v.record).items() if not every.get(run, {}).get("live")}
    out = []
    for source, name in NAMES.items():
        mine = [(r, run) for r, run in every.items() if run["source"] == source and run["at"]]
        if not mine:
            continue
        mine.sort(key=lambda x: (_when(x[1]), x[0]), reverse=True)
        lines = [run_line(v, r, run, removed.get(r), plural) for r, run in mine]
        live = sum(1 for ln in lines if not ln["removed"])
        # Show all counts what it shows: a run removed under a day ago is there with Restore (round 40, G-4: it hid
        # behind "Show all (0)")
        shown = sum(1 for ln in lines if not ln["removed"] or ln["restorable"])
        # the last import that still stands; with every run removed, the last one, said so
        standing = [run for r, run in mine if r not in removed] or [run for _r, run in mine]
        text = f"{name} \u00b7 last import {v.date(day_of(standing[0]['at']))}" + ("" if live else " \u00b7 removed")
        out.append(
            {
                "source": source,
                "text": text,
                "show_all": f"Show all ({shown}) \u203a",
                "live": live,
                "runs": lines,
                "sort": _when(standing[0]),
            }
        )
    out.sort(key=lambda s: s["sort"], reverse=True)
    return [{k: v for k, v in s.items() if k != "sort"} for s in out]
