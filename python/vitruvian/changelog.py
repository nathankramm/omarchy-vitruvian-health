"""Records as a changelog (D167): what was added, grouped and dated, and Remove by document
(D173: Undo on a line is Remove, and Restore brings a removed document back)."""

import posixpath

from . import apple_health, dictionary, health_connect, import_runs, units, unzip, whoop
from .clock import day_of, iso, time_order
from .record import gone, voided
from .store import new_id

GROUPS = (
    ("labs", "Lab reports"),
    ("imports", "Imports"),
    ("typed", "Typed notes"),
    ("other", "Other documents"),
    ("entries", "Your entries"),
)
# a value typed at a check-in, a weigh-in or onboarding, each with Remove (round 33, M15: a weigh-in of 255 lb
# confirmed by mistake couldn't be taken back); height stays Your details'
HAND = {"checkin": "Check-in", "quick": "Weigh-in", "onboarding": "Onboarding"}
HAND_DAYS = 90
ENTRY = "entry:"
# a line's kind, as the banner says it; a line never repeats its group's heading (D173)
KIND = {"labs": "Lab report", "typed": "Typed note"}
# an "other" document by what it holds, never "Document" (D173)
SCAN_METRICS = ("body_fat_pct", "lean_mass")
# a typed note's document name starts with this (verbs_add.typed_name, D138)
TYPED_NAME = "Typed note"
# each group shows its newest lines first; the rest behind "Show all (n) ›"
SHOWN = 3


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _doc_key(e):
    """One document added: its proposal id; an entry from before proposal ids, its sha256. Remove and Restore are
    keyed by it, so a document from before ids has them too (round 30, B-9)."""
    return e.get("proposal") or "sha:" + str((e.get("doc") or {}).get("sha256"))


def of_document(e, key):
    """`e` is a value this document added: by its proposal id, or, from before ids, by its "sha:" key."""
    if e.get("source") != "document":
        return False
    if e.get("proposal"):
        return e["proposal"] == key
    return isinstance(e.get("doc"), dict) and _doc_key(e) == key


def adds(record):
    """{key: [live entries]} for every document added (documents and typed notes)."""
    out = {}
    for e in record.entries:
        if e.get("source") == "document" and e.get("doc"):
            out.setdefault(_doc_key(e), []).append(e)
    return out


def kind_of(entries):
    """labs | typed | other: a typed note by its request's flag (by its name before the flag, round 26), a lab report
    when it holds a lab."""
    doc = entries[0].get("doc") or {}
    typed = doc["typed"] if "typed" in doc else str(doc.get("name") or "").startswith(TYPED_NAME)
    if typed is True:
        return "typed"
    if any((dictionary.get(e["metric"]) or {}).get("group") == "labs" for e in entries):
        return "labs"
    return "other"


# a product's export added as a document, named by the product: by a word of its name or one of its own file names
# (round 65, D515: a WHOOP sleeps.csv read "Data file"), or a data file carrying WHOOP's own column names (round 63).
# Records' name only: what Add takes or refuses reads the file itself (whoop.is_own)
PRODUCTS = (
    ("WHOOP export", ("whoop",), whoop.OWN_FILES),
    ("Health Connect export", ("health connect", "health_connect", "healthconnect"), (health_connect.MEMBER,)),
    (
        "Apple Health export",
        ("apple health", "apple_health"),
        (posixpath.basename(apple_health.MEMBER), "export_cda.xml"),
    ),
)
WHOOP_COLUMNS = {c.lower() for c in (whoop.RHR, whoop.HRV, whoop.ASLEEP)}


def _names(entries):
    return {str((e.get("doc") or {}).get("name") or "") for e in entries}


def data_file(entries):
    """A CSV, TSV, JSON or XML file, or a zip that held only such files (its values keep `data`)."""
    return any((e.get("doc") or {}).get("data") is True for e in entries) or any(
        name.lower().endswith(unzip.DATA) for name in _names(entries)
    )


def product_export(entries):
    """ "WHOOP export", "Health Connect export" or "Apple Health export" for a file of its export, else ""."""
    names = {name.lower() for name in _names(entries)}
    for product, words, files in PRODUCTS:
        if any(name in files or any(w in name for w in words) for name in names):
            return product
    labels = {str((e.get("orig") or {}).get("label") or "").strip().lower() for e in entries}
    return "WHOOP export" if data_file(entries) and labels & WHOOP_COLUMNS else ""


def other_kind(entries):
    """ "DEXA scan" when the document says so, "Body scan" for another body-composition report, a product's export by
    its name ("WHOOP export", D515), "Data file" for any other data file (round 63: a wearable's CSV read "Visit note"),
    else "Visit note": the readings a visit takes (D173)."""
    words = " ".join(
        f"{(e.get('doc') or {}).get('name') or ''} {(e.get('orig') or {}).get('label') or ''}" for e in entries
    ).lower()
    if "dexa" in words or "dxa" in words:
        return "DEXA scan"
    if any(e["metric"] in SCAN_METRICS for e in entries):
        return "Body scan"
    product = product_export(entries)
    if product:
        return product
    if data_file(entries):
        return "Data file"
    return "Visit note"


def kind_name(entries):
    """The document's kind, in the same word the banner and Records use (D174)."""
    kind = kind_of(entries)
    return other_kind(entries) if kind == "other" else KIND[kind]


def in_sentence(kind):
    """ "lab report", "DEXA scan": a lower-case first letter, an acronym or a product's name kept (D175, D515)."""
    if kind[:2].isupper() or kind in {product for product, _, _ in PRODUCTS}:
        return kind
    return kind[:1].lower() + kind[1:]


def newest_day(entries):
    return max(day_of(e["date"]) for e in entries)


# the most other days a line names one by one; past them it names the range (D516)
OTHER_DAYS = 3


def other_days(v, days):
    """ "Also from Jun 2 and Mar 3": the other days a document's values are from, newest first, so every saved value's
    date shows in Records, a date read one way round included (round 64). Past OTHER_DAYS of them, the range and the
    count of days with values, "From May 2 to Oct 14, 166 days" (D516): a date read a year off is still one of its
    ends. "" when they share one day."""
    ordered = sorted(set(days), reverse=True)
    rest = ordered[1:]
    if len(rest) > OTHER_DAYS:
        return f"From {v.date(ordered[-1])} to {v.date(ordered[0])}, {plural(len(ordered), 'day')}"
    said = [v.date(d) for d in rest]
    if len(said) > 1:
        return f"Also from {', '.join(said[:-1])} and {said[-1]}"
    return f"Also from {said[0]}" if said else ""


def typed_values(v, entries, count):
    """A typed note's values after its count, so two notes on one day tell apart (round 33, M17)."""
    if kind_of(entries) != "typed":
        return count
    said = [
        f"{dictionary.get(e['metric'])['label']} {units.value_text(e['metric'], e['value'], v.sys)}" for e in entries
    ]
    more = f" and {len(said) - 3} more" if len(said) > 3 else ""
    return f"{count}: {', '.join(said[:3])}{more}"


def doc_line(v, key, entries, removed=False):
    kind = kind_of(entries)
    day = newest_day(entries)
    count = plural(len(entries), "value")
    pid = entries[0].get("proposal") or key
    return {
        "group": kind,
        # date · count · file name, in columns; the group's heading is the kind (D173)
        "date": v.date(day),
        "days": other_days(v, [day_of(e["date"]) for e in entries]),
        "what": f"{other_kind(entries)} · {count}" if kind == "other" else typed_values(v, entries, count),
        # the file's name, dim; a typed note's name only repeats its date
        "name": "" if kind == "typed" else str((entries[0].get("doc") or {}).get("name") or ""),
        # Remove is keyed by the proposal id, never the sha256 (identical typed notes share one); one from before ids by
        # its "sha:" key, which already joins them in one line (round 30, B-9)
        "proposal": pid,
        "remove": bool(pid) and not removed,
        "remove_ask": f"Remove {count}?",
        # removed: "Removed · Restore" for a day after the Remove (D173; round 35, G-2)
        "removed": removed,
        "restorable": removed and import_runs.restorable(v, pid),
        "sort": (day.isoformat(), max(time_order(e.get("recorded")) for e in entries)),
    }


def waiting_line(v, request, rows, entries, view=""):
    """The document whose values wait, on its own line, first in its kind's group: "12 saved, 1 to check", Keep all and
    View beside Remove, and the values beneath it (round 64: no Review screen). `rows` are its rows still waiting,
    `entries` the values it saved already; once none waits it is the document's own line again. A reply that could not
    be read is "Not read", with why beneath. `view`: "View ›" when its stored copy can be opened."""
    doc = request.get("document") or {}
    shown = {"name": doc.get("name") or "", "typed": doc.get("typed") is True}
    if request.get("data") is True and all(str(f).lower().endswith(unzip.DATA) for f in request.get("files") or []):
        shown["data"] = True
    waiting = [
        {"metric": r["metric"], "doc": shown, "orig": {"label": r.get("label") or ""}, "date": r.get("date")}
        for r in rows
        if dictionary.get(r.get("metric")) is not None
    ]
    held = entries + waiting
    kind = kind_of(held) if held else "other"
    count = waiting_count(len(entries), len(rows))
    days = [day_of(e["date"]) for e in held if e.get("date")] or [day_of(request.get("started") or v.today.isoformat())]
    total = plural(len(rows) + len(entries), "value")
    return {
        "group": kind,
        "date": v.date(max(days)),
        # the days its saved values are from: what waits says its own date beneath
        "days": other_days(v, [day_of(e["date"]) for e in entries if e.get("date")] + [max(days)]),
        "what": f"{other_kind(held)} \u00b7 {count}" if kind == "other" and held else count,
        "name": "" if kind == "typed" else shown["name"],
        "proposal": request.get("request_id") or "",
        "waiting": True,
        "view": view,
        "remove": True,
        "remove_ask": f"Remove {total}?" if rows or entries else "Remove it?",
        "removed": False,
        "restorable": False,
        # first in its group while it waits: never behind Show all
        "sort": ("~",),
    }


def waiting_count(saved, waiting):
    """ "12 saved, 1 to check", "1 to check", or "Not read" for a reply with nothing to check."""
    if not waiting:
        return "Not read" if not saved else f"{saved} saved"
    return f"{saved} saved, {waiting} to check" if saved else f"{waiting} to check"


def removed_docs(record):
    """{proposal id: [the entries Remove voided]} for each document removed and not restored: its
    Remove voids still count and none of its values is live (D173)."""
    out_of = gone(record.all)
    live = {_doc_key(e) for e in record.entries if e.get("source") == "document"}
    targets = {}
    for e in record.all:
        if e.get("void") and e.get("undo") and e["id"] not in out_of and e["undo"] not in live:
            targets.setdefault(e["undo"], set()).add(e["supersedes"])
    out = {}
    for e in record.all:
        if e.get("source") != "document" or dictionary.get(e.get("metric")) is None:
            continue
        for pid, ids in targets.items():
            if e["id"] in ids:
                out.setdefault(pid, []).append(e)
    return out


def import_group(v):
    """Imports (round 26): one line per source, "Apple Health · last import Nov 11", and every run behind its Show
    all, each with Remove and Restore as a document has (D173)."""
    sources = import_runs.source_lines(v, plural)
    if not sources:
        return []
    return [
        {
            "id": "imports",
            "title": dict(GROUPS)["imports"],
            "live": sum(s["live"] for s in sources),
            "lines": [],
            "more": [],
            "show_all": "",
            "sources": sources,
        }
    ]


def _hand(e, v):
    return (
        e.get("source") in HAND
        and e.get("metric") != "height"
        and dictionary.get(e.get("metric")) is not None
        and (v.today - day_of(e["date"])).days <= HAND_DAYS
    )


def hand_line(v, e, removed=False):
    """One typed value: "Weight 255.1 lb", how it came, and Remove keyed by its own id."""
    label = dictionary.get(e["metric"])["label"]
    return {
        "group": "entries",
        "date": v.date(day_of(e["date"])),
        "what": f"{label} {units.value_text(e['metric'], e['value'], v.sys)}",
        "name": HAND[e["source"]],
        "proposal": ENTRY + e["id"],
        "remove": not removed,
        "remove_ask": "Remove 1 value?",
        "removed": removed,
        "restorable": removed and import_runs.restorable(v, ENTRY + e["id"]),
        "sort": (day_of(e["date"]).isoformat(), time_order(e.get("recorded"))),
    }


def hand_lines(v):
    """Each value typed in the last 90 days that counts, and each one Remove took out and nothing restored."""
    lines = [hand_line(v, e) for e in v.record.entries if _hand(e, v)]
    out_of, live = gone(v.record.all), {e["id"] for e in v.record.entries}
    taken = {
        e["supersedes"]
        for e in v.record.all
        if e.get("void") and str(e.get("undo") or "").startswith(ENTRY) and e["id"] not in out_of
    }
    return lines + [hand_line(v, e, True) for e in v.record.all if e["id"] in taken - live and _hand(e, v)]


def hand_entry(record, key):
    """The live typed value a Remove key names, or None."""
    wanted = key[len(ENTRY) :] if key.startswith(ENTRY) else None
    return next((e for e in record.entries if e["id"] == wanted and e.get("source") in HAND), None)


def groups(v, waiting=None):
    """`waiting`: the line of the document whose values wait, in place of its own line until none does."""
    shown = waiting["proposal"] if waiting else None
    lines = [doc_line(v, k, es) for k, es in adds(v.record).items() if k != shown] + ([waiting] if waiting else [])
    lines += [doc_line(v, pid, es, removed=True) for pid, es in removed_docs(v.record).items()]
    lines += hand_lines(v)
    out = []
    for gid, title in GROUPS:
        if gid == "imports":
            out += import_group(v)
            continue
        mine = sorted((ln for ln in lines if ln["group"] == gid), key=lambda ln: ln["sort"], reverse=True)
        if not mine:
            continue
        shown, more = _split(mine)
        live = sum(1 for ln in mine if not ln["removed"])
        out.append(
            {
                "id": gid,
                "title": title,
                "live": live,
                "lines": shown,
                "more": more,
                "show_all": f"Show all ({live}) ›" if live > SHOWN else "",
                "sources": [],
            }
        )
    return out


def _split(lines):
    """The newest SHOWN live lines, and a removed one in its place among them; the rest after.
    The window shows a removed line for a day after its Remove (`restorable`; D173, round 35's G-2)."""
    shown, live = [], 0
    for n, ln in enumerate(lines):
        if live == SHOWN:
            return shown, [_painted(x) for x in lines[n:]]
        shown.append(_painted(ln))
        live += not ln["removed"]
    return shown, []


def _painted(line):
    keys = ("date", "what", "name", "proposal", "remove", "remove_ask", "removed", "restorable")
    extra = {"waiting": line.get("waiting", False), "view": line.get("view", ""), "days": line.get("days", "")}
    return {**{k: line[k] for k in keys}, **extra}


# ---- Remove (Undo) and Restore ------------------------------------------------------------


def _document_values(record, proposal_id):
    """Every value this document added that no void withdraws: a row's first reading and each correction of it too,
    or one would come back the moment the one after it went (D183; round 24 B7: two corrections brought back the
    first misread value)."""
    withdrawn = voided(record.all)
    mine = (e for e in record.all if of_document(e, proposal_id))
    return [e for e in mine if not e.get("void") and e["id"] not in withdrawn]


def _voids(targets, source, proposal_id, now):
    """One void entry for each target, by `supersedes`, marked with what made it and its document."""
    return [
        {
            "id": new_id(),
            "recorded": iso(now),
            "metric": e["metric"],
            "date": e["date"],
            "source": source,
            "void": True,
            "supersedes": e["id"],
            source: proposal_id,
        }
        for e in targets
    ]


def undo_entries(record, proposal_id, now):
    """Void entries for every live entry this document's proposal approved (D167). Append-only:
    each voids its target by `supersedes`."""
    return _voids(_document_values(record, proposal_id), "undo", proposal_id, now)


def undo_import(record, run, now):
    """Remove for an import run (round 26): a void for each of its values, so what it had replaced is current again;
    one a later run replaced is voided too, so removing that run never brings it back (round 28, review #21)."""
    return _voids(import_runs.brought(record, run), "undo", run, now)


def restore_entries(record, proposal_id, now):
    """Restore (D173): voids exactly the Remove voids of this document that still count, so the
    entries they voided are live again. Append-only, like Remove. A value whose import key counts again by now through
    a value it never replaced, the same zip imported since, stays out: it would count twice (round 28, review #21)."""
    out_of = gone(record.all)
    by_id = {e["id"]: e for e in record.all}
    keys = record.keys()
    targets = [
        e
        for e in record.all
        if e.get("void")
        and e.get("undo") == proposal_id
        and e["id"] not in out_of
        and e.get("source") == "undo"
        and not _counted_again(keys, by_id, by_id.get(e.get("supersedes")))
    ]
    return _voids(targets, "restore", proposal_id, now)


def _counted_again(keys, by_id, value):
    """Its key counts now through a value that neither it replaced nor replaced it: one a later run brought over it
    keeps it replaced once restored, and gives it back when that run goes (round 35, B-1)."""
    key = (value or {}).get("key")
    owner = keys.get(key) if key else None
    if owner is None or owner["id"] == value.get("supersedes"):
        return False
    return not _replaces(by_id, owner, value["id"])


def _replaces(by_id, entry, target_id):
    """`entry` replaced `target_id`, directly or through the values between them."""
    seen = set()
    while entry is not None and entry.get("supersedes") and entry["id"] not in seen:
        if entry["supersedes"] == target_id:
            return True
        seen.add(entry["id"])
        entry = by_id.get(entry["supersedes"])
    return False
