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


def failed(store, run):
    """`run` is a run Vitruvian made whose file wasn't imported."""
    log = store.read_json(log_name(run)) if own_id(run) else None
    return isinstance(log, dict) and log.get("state") == "failed"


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
            "message": str(log.get("message") or ""),
            "days": log.get("days"),
            # its values that wait to be checked, which no index entry holds yet (round 29)
            "held": log.get("held") if isinstance(log.get("held"), int) else 0,
            "ever": 0,
            "live": [],
            "dates": set(),
        }
    live = {e["id"] for e in record.entries}
    for e in record.all:
        if not is_import(e) or dictionary.get(e.get("metric")) is None:
            continue
        run = out.setdefault(run_of(e), _run_of_values(e))
        run["ever"] += 1
        run["dates"].add(str(e.get("date") or "")[:10])
        if e["id"] in live:
            run["live"].append(e)
    return out


def _run_of_values(e):
    """A run from before runs had lines, known by its values alone."""
    at = e.get("recorded")
    return {
        "source": e["source"],
        "name": "",
        "at": at,
        "state": "done",
        "message": "",
        "days": None,
        "held": 0,
        "ever": 0,
        "live": [],
        "dates": set(),
    }


def _when(run):
    return (str(run["at"] or "")[:10], time_order(run["at"]))


# a file that wasn't imported, why in a few words, by the words its refusal starts with (round 78, item 104): those of
# 0.1.23 too, which a run's line from then keeps. tests/test_records_imports.py holds each refusal Vitruvian says now
WHY_NOT = (
    ("This file was exported with Summarize Data on", "Summarize Data was on"),
    ("This file is over 256 MB", "too big"),
    ("This file is too big", "too big"),
    ("This file was exported with Version 1", "Version 1"),
    ("This file adds up readings by week or month", "added up by week or month"),
    ("Vitruvian can't read this Health Auto Export file", "not in Version 2's format"),
    ("This zip is damaged", "the zip is damaged"),
    ("This file is not ", "not an export Vitruvian reads"),
    ("You stopped the import", "you stopped it"),
)
# the line any other failed read says: "Vitruvian could not read this Apple Health export: <cause>. Export it again …"
COULD_NOT = re.compile(r"Vitruvian could not read this .+? export: (.+?)\. Export it again")


def why_not(message):
    """A refused file's cause in a few words; "it couldn't be read" for one not known."""
    said = next((why for start, why in WHY_NOT if message.startswith(start)), None)
    if said:
        return said
    m = COULD_NOT.match(message)
    return m.group(1) if m else "it couldn't be read"


def days_text(v, run, plural):
    """ "From Nov 20 to Dec 19, 30 days": the days the file held values on, as its log kept them, else the days of the
    values it brought; "" for none."""
    span = run.get("days")
    if isinstance(span, dict) and span.get("count"):
        first, last, count = day_of(span["first"]), day_of(span["last"]), int(span["count"])
    elif run["dates"]:
        days = sorted(d for d in run["dates"] if d)
        first, last, count = day_of(days[0]), day_of(days[-1]), len(days)
    else:
        return ""
    if count == 1:
        return f"On {v.date(first)}"
    return f"From {v.date(first)} to {v.date(last)}, {plural(count, 'day')}"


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
    refused = run["state"] == "failed"
    return {
        "date": v.date(day_of(run["at"])) if run["at"] else "",
        "what": _what(run, removed, plural),
        "name": run["name"],
        "proposal": run_id,
        # a file not imported brought nothing: its Remove takes out its line only (round 78)
        "remove": bool(run["live"]) or refused,
        "remove_ask": "Remove this line?" if refused else f"Remove {count}?",
        "removed": removed is not None,
        "restorable": removed is not None and restorable(v, run_id),
        "why": why_not(run["message"]) if refused else "",
        "days": "" if refused else days_text(v, run, plural),
    }


def _imported(mine):
    """The runs that brought a value, kept or waiting: a refused file, or one with nothing new, is no import (round 78,
    item 104)."""
    return [(r, run) for r, run in mine if run["state"] != "failed" and (run["ever"] or run["held"])]


def _standing(mine, removed):
    """The runs newest first that the source's line dates: the imports that stand, else every import, else every run."""
    imported = _imported(mine)
    return (
        [run for r, run in imported if r not in removed] or [run for _r, run in imported] or [run for _r, run in mine]
    )


def _last_import(v, mine, removed):
    """ "last import Nov 11", " · removed" when every import was removed; "nothing imported yet" with none."""
    imported = _imported(mine)
    if not imported:
        return "nothing imported yet"
    last = f"last import {v.date(day_of(_standing(mine, removed)[0]['at']))}"
    return last if any(r not in removed for r, _run in imported) else f"{last} \u00b7 removed"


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
        out.append(
            {
                "source": source,
                "text": f"{name} \u00b7 {_last_import(v, mine, removed)}",
                "show_all": f"Show all ({shown}) \u203a",
                "live": live,
                "runs": lines,
                "sort": _when(_standing(mine, removed)[0]),
            }
        )
    out.sort(key=lambda s: s["sort"], reverse=True)
    return [{k: v for k, v in s.items() if k != "sort"} for s in out]
