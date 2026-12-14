"""Intake saves on its own (D168): when a proposal passes proposal-check, its ready rows are
saved at once; a flagged row waits on its document's Records line, and a banner says what was added (round 64)."""

import datetime as dt
import os

from . import changelog, identity, jobs, profile, proposal
from .clock import day_of, iso

# the banner's document, until it is dismissed, the next import or document, or a week on (round 72)
BANNER = "intake.json"
# the last proposal-check: the window waits for the agent's own check, never runs one (D168)
CHECKED = "proposal-check.json"


def saved_rows(entries, pid):
    """Row numbers of this proposal already in the index (saved on their own or approved)."""
    return {e["row"] for e in entries if e.get("proposal") == pid and isinstance(e.get("row"), int)}


def proposal_entry_ids(entries, pid):
    return [e["id"] for e in entries if e.get("proposal") == pid and e.get("source") == "document"]


def unsaved(rows, saved):
    """The rows the record doesn't hold as they read now: a saved row the agent rewrote is one (D183)."""
    return [r for r in rows if r["row"] not in saved or r.get("replaces")]


def still_open(rows, saved, gone=()):
    """After the user saves rows (D173): the rows that still wait, held or to check. A row already in the record
    ("duplicate") never does on its own, nor one the person dropped (`gone`)."""
    return [r for r in unsaved(rows, saved) if r["status"] != "duplicate" and r["row"] not in gone]


# beside a proposal's row fixes in fixes.json: the rows the person dropped (✗), which never save (round 64)
DROPPED = "dropped"


def dropped(fixes):
    """The row numbers the person dropped from this proposal's fixes."""
    rows = (fixes or {}).get(DROPPED) if isinstance(fixes, dict) else None
    return {n for n in rows if isinstance(n, int) and not isinstance(n, bool)} if isinstance(rows, list) else set()


def autosave(store, checked, request, now):
    """Saves every ok row not saved yet (approved_via "auto"); returns (saved now, still waiting).
    With nothing left to wait for, the proposal is archived as approved: one with no rows too, whose banner says nothing
    was found (round 64: Review's Done is gone). The record is read and the rows saved under one lock: two checks at
    once both read it before either saved, and saved every row twice (round 38, B-4)."""
    pid = request["request_id"]
    with store.locked():
        entries, _ = store.read_index()
        already = saved_rows(entries, pid)
        gone = dropped((store.read_json("fixes.json") or {}).get(pid))
        # every value that passes every check saves, whatever read it: only a flagged one waits (round 64)
        ready = [r["row"] for r in checked.rows if r["status"] == "ok" and r["row"] not in already | gone]
        new, _ = proposal.entries(checked.rows, ready, request, now, "auto")
        store.append_index(new, held=True)
        # a row already in the record waits for nothing, so a duplicates-only document closes itself (M-92)
        left = still_open(checked.rows, already | set(ready), gone)
        # the banner says what this document did, values added or not: one to check is said there too (round 64)
        store.write_json(BANNER, {"proposal": pid, "at": iso(now)})
        # a second check at once finds the proposal archived by the first, and leaves that archive whole
        if not left and store.has("proposal.json"):
            archive_approved(store, pid, entries + new, now, held=True)
    return len(new), len(left)


# a row's value, a unit and the metric's id are the reading itself: only a labeled ID or a phone comes out of them, so
# a five-digit count is never taken for a ZIP; every other word of the proposal is scrubbed whole (round 35, E-5)
READING_KEYS = ("value_as_written", "unit_as_written", "metric", "row")


def kept_proposal(raw, request):
    """The agent's proposal as it is archived: its own keys only, and every word with the ID, phone and address forms
    taken out, as everything else Vitruvian keeps (round 24, E9: a patient ID in a label; round 35, E-5: in the kind,
    a date, a range, a page and a key of the agent's own)."""
    if not isinstance(raw, dict):
        return raw
    out = {k: _kept_text(x) for k, x in raw.items() if k in proposal.TOP_KEYS and k not in ("rows", "answer_key")}
    if isinstance(raw.get("rows"), list):
        out["rows"] = [_kept_row(r, proposal.ROW_KEYS) for r in raw["rows"]]
    return _own_strings_kept(out, raw, request)


def _own_strings_kept(out, raw, request):
    """Vitruvian's own strings, the Add's id and its document's hash, kept whole where the proposal gives them as the
    request does: the scrub took a run of digits in them for an ID and emptied them (round 54, R54-4)."""
    if not isinstance(request, dict):
        return out
    rid = request.get("request_id")
    if isinstance(rid, str) and raw.get("request_id") == rid:
        out["request_id"] = rid
    sha = _document(request).get("sha256")
    if isinstance(sha, str) and _document(raw).get("sha256") == sha:
        out["document"]["sha256"] = sha
    return out


def _document(obj):
    doc = obj.get("document")
    return doc if isinstance(doc, dict) else {}


def _kept_text(x):
    """Every string in it scrubbed, however deep: a patient's name and birth date too (round 62, R62-7)."""
    if isinstance(x, str):
        return identity.person_out(profile.scrub(x))
    if isinstance(x, dict):
        return {k: _kept_text(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_kept_text(v) for v in x]
    return x


def _kept_row(row, keys):
    if not isinstance(row, dict):
        return row
    out = {}
    for k, v in row.items():
        if k not in keys:
            continue
        reading = k in READING_KEYS and isinstance(v, str)
        out[k] = identity.numbers_out(identity.bounded(v)) if reading else _kept_text(identity.bounded(v))
    return out


def archive_approved(store, pid, entries, now, held=False):
    """`held`: the caller holds the folder's lock already."""
    raw = store.read_json("proposal.json", agent_written=True)
    fixes_all = store.read_json("fixes.json") or {}
    store.write_json(
        os.path.join("proposals", f"{pid}.json"),
        {
            "action": "approved",
            "at": iso(now),
            "proposal": kept_proposal(raw, store.read_json("request.json")),
            "fixes": fixes_all.get(pid, {}),
            "rows": sorted(saved_rows(entries, pid)),
            "entries": proposal_entry_ids(entries, pid),
        },
    )
    store.remove("proposal.json")
    drop_review_copy(store)
    if pid not in fixes_all:
        return
    if held:
        store.write_json("fixes.json", {k: v for k, v in fixes_all.items() if k != pid})
        return
    store.update_json("fixes.json", lambda d: {k: v for k, v in (d or {}).items() if k != pid})


def put_back_review(store):
    """proposal.json put back from the check's own copy when a late answer from an earlier Add took its place (round
    40, D2-3: the waiting rows went without a word, and Add waited again for an answer that had come); True if so."""
    stamp, req = store.read_json(CHECKED), store.read_json("request.json")
    if not isinstance(stamp, dict) or not isinstance(stamp.get("review"), dict) or not isinstance(req, dict):
        return False
    if req.get("kind") != "add" or stamp.get("request_id") != req.get("request_id"):
        return False
    raw = store.read_json("proposal.json", agent_written=True)
    if not isinstance(raw, dict):
        return False
    if raw.get("request_id") == req["request_id"] and ("answer_key" not in raw or proposal.keyed(raw, req)):
        return False
    store.write_json("proposal.json", stamp["review"])
    # the stamp's time after the proposal's: the copy put back is the one checked
    store.write_json(CHECKED, stamp)
    return True


def drop_review_copy(store):
    """The check's copy of a Review goes when the Review ends: the agent's note is kept nowhere else (round 40, M5)."""
    stamp = store.read_json(CHECKED)
    if isinstance(stamp, dict) and "review" in stamp:
        store.write_json(CHECKED, {k: v for k, v in stamp.items() if k != "review"})


def checked_for(store, pid):
    """The agent's last proposal-check for this request passed."""
    c = store.read_json(CHECKED)
    return isinstance(c, dict) and c.get("request_id") == pid and c.get("ok") is True


# an empty proposal: the agent read the document and found nothing to propose (D132)
NOTHING_FOUND = "Nothing Vitruvian tracks was found in {name}."


def banner(v, held=None):
    """ "Added 7 values from your Oct 17 lab report", with Undo, and " · 1 to check" when one waits on its line;
    "1 value from labs.pdf to check" when none saved; "Nothing Vitruvian tracks was found in labs.pdf."; or None (D168,
    round 64). `held`: the card's values that wait."""
    b = v.store.read_json(BANNER)
    if not isinstance(b, dict) or not b.get("proposal") or _week_on(v, b):
        return None
    pid = b["proposal"]
    mine = [e for e in v.record.entries if e.get("proposal") == pid and e.get("source") == "document"]
    waiting = len(held["rows"]) if isinstance(held, dict) and held.get("id") == pid else 0
    to_check = f" \u00b7 {waiting} to check" if waiting else ""
    note = agent_note(v.store, pid)
    if not mine:
        text = _unsaved_text(v.store, pid, waiting)
        return {"text": text, "proposal": pid, "undo": "", "ask": "", "note": note} if text else None
    kind = changelog.in_sentence(changelog.kind_name(mine))
    day = max(day_of(e["date"]) for e in mine)
    return {
        "text": f"Added {changelog.plural(len(mine), 'value')} from your {v.date(day)} {kind}{to_check}",
        "proposal": pid,
        "undo": "Undo",
        # Undo asks first and is restorable, as Remove is (review B3, round 25)
        "ask": f"Remove {changelog.plural(len(mine), 'value')}?",
        "note": note,
    }


def _week_on(v, b):
    """The banner ends on its own a week after its document was checked; its document's Records line keeps Remove
    (round 72). One whose time can't be read ends as before: Dismiss, or the next import or document."""
    try:
        at = dt.datetime.fromisoformat(str(b.get("at")))
    except ValueError:
        return False
    at = at if at.tzinfo else at.astimezone()
    return (v.now - at).total_seconds() > jobs.NOTICE_SECONDS


def _unsaved_text(store, pid, waiting):
    """A document none of whose values saved: what waits from it, or that it held nothing Vitruvian tracks."""
    name = jobs.document_name(jobs.read_request(store)) if _requested(store, pid) else ""
    if waiting:
        return f"{changelog.plural(waiting, 'value')} from {name or 'your document'} to check"
    archived = store.read_json(os.path.join("proposals", f"{pid}.json"))
    raw = archived.get("proposal") if isinstance(archived, dict) else None
    found_none = isinstance(raw, dict) and raw.get("rows") == [] and archived.get("action") == "approved"
    return NOTHING_FOUND.format(name=name or "this document") if found_none else ""


def _requested(store, pid):
    req = store.read_json("request.json")
    return isinstance(req, dict) and req.get("request_id") == pid


def agent_note(store, pid):
    """The agent's note on a document, once nothing of it waits to show it: its one chance to say what was left out
    (M-94)."""
    archived = store.read_json(os.path.join("proposals", f"{pid}.json"))
    raw = archived.get("proposal") if isinstance(archived, dict) else None
    notes = shown_note(raw.get("notes")) if isinstance(raw, dict) else ""
    return f"Your agent's note: {notes}" if notes else ""


# as its waiting values show it (round 33, D1-12: a 2,569-character note with a phone number came back whole in the
# banner)
NOTE_CHARS = 200


# a note that names a link or a command is never painted, under a document's line or in the banner (round 38, D1-10)
NOTE_WITHHELD = "Vitruvian doesn't show this note: it holds a link or a command."


def shown_note(notes):
    """The agent's note as the window shows it: no ID, phone or address forms, and cut at a word to NOTE_CHARS."""
    text = identity.person_out(profile.scrub(str(notes or "")))
    if proposal.LINK_OR_COMMAND.search(text):
        return NOTE_WITHHELD
    if len(text) <= NOTE_CHARS:
        return text
    cut = text[: NOTE_CHARS - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "…"
