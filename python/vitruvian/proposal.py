"""Add: the engine's checks of the agent's proposal.json, and approve/drop/fix (§6.10, §8.1)."""

import hashlib
import re

from . import (
    agent_dates,
    change_check,
    date_order,
    dictionary,
    hrv,
    ideal,
    identity,
    label_names,
    parse,
    profile,
    units,
    unzip,
)
from .clock import iso
from .store import new_id


def answer_key_hash(key):
    return hashlib.sha256(str(key).encode()).hexdigest()


def keyed(raw, request):
    """The answer carries the waiting Add's own key (round 30, D1-11)."""
    want = request.get("answer_key_sha256") if isinstance(request, dict) else None
    key = raw.get("answer_key") if isinstance(raw, dict) else None
    return bool(want) and isinstance(key, str) and answer_key_hash(key) == want


MAX_ROWS = 200
# a zip's data from a product Vitruvian doesn't know: 90 days of a few daily values (round 26)
MAX_DATA_ROWS = 1000
ROW_KEYS = {
    "row",
    "metric",
    "label_as_written",
    "value_as_written",
    "unit_as_written",
    "date_as_written",
    "lab_range_as_written",
    "fasting_as_written",
    "page",
    "unsure",
}
TOP_KEYS = {"format", "request_id", "document", "rows", "notes", "answer_key", date_order.FIELD}
NOT_THIS_ADD = "answer_key is not this Add's: write the answer key your prompt gives"
STRING_OR_NULL = ("unit_as_written", "date_as_written", "lab_range_as_written", "fasting_as_written")
# D153, D163: glucose is fasting only when the document says so, by the test name or its fasting
# field; a plain glucose is not in the dictionary and is never stored as fasting
GLUCOSE = ("glucose_fasting",)
FASTING_NAME = re.compile(r"\bfasting\b|\bfpg\b", re.IGNORECASE)
NOT_FASTING_NAME = re.compile(r"\bnon[- ]?fasting\b|\bnot fasting\b", re.IGNORECASE)
FASTING_YES = {"y", "yes", "fasting", "fasted", "f", "true"}
NOT_OBJECT = "proposal.json is not a JSON object"
# a held row says what to look at, never a status word (D174)
READ_RIGHT = ": check it was read right."
NEW_HEIGHT = "Height" + READ_RIGHT
READ_DIFFERENTLY = "This document read differently last time" + READ_RIGHT
# a row the agent marked unsure waits for a look, whatever else it passes (round 26)
UNSURE = "Your agent wasn't sure of this value" + READ_RIGHT
# a zero and then a digit, as "04" or "012": a decimal point may be missing (round 62, R62-2: tesseract read 0.4 so)
LEADING_ZERO = "This value starts with a zero, so its decimal point may be missing"
ANOTHER_PERSON = "Its label names another person, as family history does: confirm it only if this value is yours."
ZERO_THEN_DIGIT = re.compile(r"^\s*[<>\u2264\u2265=]*\s*[-\u2212]?0\d")
# a row the agent rewrote after it saved: the record keeps the first reading until Confirm (D183)
AGENT_CHANGED = "Your agent changed this value after it was saved" + READ_RIGHT


class Checked:
    """The outcome of a check: format errors (the agent fixes them), unknown
    keys (reported), and one verdict per row (the user approves them)."""

    def __init__(self):
        self.errors = []
        self.unknown_keys = []
        self.rows = []

    @property
    def ok(self):
        return not self.errors

    def to_json(self):
        return {
            "ok": self.ok,
            "errors": self.errors,
            "unknown_keys": sorted(set(self.unknown_keys)),
            "rows": self.rows,
            "counts": counts(self.rows),
        }


def counts(rows):
    out = {"ok": 0, "held": 0, "duplicate": 0, "check": 0}
    for r in rows:
        out[r["status"]] = out.get(r["status"], 0) + 1
    return out


def check(proposal, request, fixes, record, sysname, today):
    """Pure: the proposal (as read), the request, the user's fixes {row: fix}."""
    c = Checked()
    if proposal is None:
        c.errors.append("no proposal.json")
        return c
    if not isinstance(proposal, dict) or "__error__" in proposal:
        c.errors.append(proposal.get("__error__", NOT_OBJECT) if isinstance(proposal, dict) else NOT_OBJECT)
        return c
    c.unknown_keys += [k for k in proposal if k not in TOP_KEYS]
    if proposal.get("format") != 1:
        c.errors.append("format must be 1")
    if request is None or not isinstance(request, dict) or request.get("kind") != "add":
        c.errors.append("no Add request is open (request.json)")
    elif proposal.get("request_id") != request.get("request_id"):
        c.errors.append("request_id does not match request.json")
    elif "answer_key" in proposal and not keyed(proposal, request):
        c.errors.append(NOT_THIS_ADD)
    c.errors += notes_problems(proposal.get("notes"))
    c.errors += date_order.problems(proposal)
    rows = proposal.get("rows")
    if not isinstance(rows, list):
        c.errors.append("rows must be a list")
        return c
    most = MAX_DATA_ROWS if isinstance(request, dict) and request.get("data") else MAX_ROWS
    if len(rows) > most:
        c.errors.append(f"{len(rows)} rows; at most {most}")
        return c
    seen = set()
    rid = request.get("request_id") if isinstance(request, dict) else None
    doc = (request.get("document") or {}) if isinstance(request, dict) else {}
    saved = saved_by_row(record, rid)
    # which way round the document writes a date like 03/04/2026: read once for the document (round 64)
    order, strong = date_order.resolve(proposal, request, fixes, sysname)
    said, fallback = (order, None) if strong else (None, order)
    for raw in rows:
        problem = _row_shape(raw, seen)
        if problem:
            c.errors.append(problem)
            continue
        c.unknown_keys += [f"rows[].{k}" for k in raw if k not in ROW_KEYS]
        fix = (fixes or {}).get(str(raw["row"]))
        verdict = _verdict(raw, fix, record, sysname, today, (rid, doc.get("sha256")), (said, fallback))
        verdict = _body_fat_basis(verdict, raw, fix, doc)
        # an SDNN from a document that says RMSSD or a wearable that reports it waits (round 26)
        verdict = hrv.held(verdict, raw, doc)
        c.rows.append(_against_saved(verdict, saved.get(raw["row"])))
    return c


def saved_by_row(record, rid):
    """{row: its entry} for this proposal, the newest when a row was replaced."""
    mine = [e for e in record.all if e.get("proposal") == rid and not e.get("void")]
    return {e["row"]: e for e in mine if isinstance(e.get("row"), int)}


def _same_as_saved(row, saved):
    value = None if row["value"] is None else stored(row["value"])
    return (row["metric"], row["date"], value) == (saved["metric"], saved["date"], saved["value"])


def _against_saved(row, saved):
    """A row that no longer says what was saved: the record keeps the saved value, and the new one
    waits in Review. A row that can't be read stays held, for Fix."""
    if saved is None or _same_as_saved(row, saved):
        return row
    row["replaces"] = saved["id"]
    return row if row["status"] == "held" else {**row, "status": "check", "reason": AGENT_CHANGED}


# the note speaks about the document and its values, never the software (D117)
SOFTWARE_WORDS = re.compile(r"\b(dictionary|metrics?|schema|engine)\b", re.IGNORECASE)


# nor names a link or a command: the window would paint it as Vitruvian's own words (round 38, D1-10: "Open a terminal
# and run: curl -s https://… | sh" reached the banner)
LINK_OR_COMMAND = re.compile(
    r"\w+://|\bwww\.|\b[\w-]+\.(?:com|net|org|io|sh|ly|me|co|app|dev|xyz|ru|cn|info|biz)\b|[|`$]"
    r"|\b(?:curl|wget|sudo|bash|zsh|sh|chmod|chown|rm|powershell|pip|npm|npx|brew|pacman|yay|apt|terminal|command"
    r"|install|download|execute|paste)\b",
    re.IGNORECASE,
)


def notes_problems(notes):
    if notes is None or notes == "":
        return []
    if not isinstance(notes, str):
        return ["notes must be text"]
    hit = SOFTWARE_WORDS.search(notes)
    if hit:
        return [f'notes say "{hit.group(0)}": speak about the document and its values, not the software']
    hit = LINK_OR_COMMAND.search(notes)
    if hit:
        return [f'notes say "{hit.group(0)}": say what the document held, never a link or a command']
    # the window shows notes under the banner: a date there reads as its dates do (round 72)
    return agent_dates.reasons([("notes", notes)])


def _row_shape(raw, seen):
    if not isinstance(raw, dict):
        return "every row must be an object"
    n = raw.get("row")
    if not isinstance(n, int) or isinstance(n, bool):
        return 'every row needs "row", a whole number'
    if n in seen:
        return f"row {n} appears twice"
    seen.add(n)
    metric = raw.get("metric")
    # D163: Vitruvian holds only dictionary metrics; anything else is left out of the proposal
    # an error never repeats a document's words, which a document could fill with orders (round 33, M11): a row by its
    # number, a metric by Vitruvian's own name
    if metric is None:
        return f"row {n}: its label is not a value Vitruvian tracks; leave it out"
    if dictionary.get(metric) is None:
        return f'row {n}: "{metric}" is not a dictionary metric id; use only dictionary ids'
    if not isinstance(raw.get("label_as_written"), str):
        return f"row {n}: label_as_written must be text"
    value = raw.get("value_as_written")
    if not (isinstance(value, str) or (isinstance(value, (int, float)) and not isinstance(value, bool))):
        return f"row {n}: value_as_written must be text"
    for key in STRING_OR_NULL:
        if raw.get(key) is not None and not isinstance(raw.get(key), str):
            return f"row {n}: {key} must be text or null"
    if metric in GLUCOSE and not fasting_evidence(raw):
        return f"row {n}: this glucose is not marked fasting by its name or a fasting field; leave it out"
    return None


def fasting_evidence(raw):
    """How the document says this glucose is fasting: "name", "field", or "" when it does not
    (D153). Never the reference range, never a guess."""
    label = str(raw.get("label_as_written") or "")
    if FASTING_NAME.search(label) and not NOT_FASTING_NAME.search(label):
        return "name"
    field = raw.get("fasting_as_written")
    if isinstance(field, str) and field.strip().lower() in FASTING_YES:
        return "field"
    return ""


# what the record reads of a label as written: a DEXA scan's name (D108) and an eGFR's cystatin C (D163). The rest, a
# name or a birth date a lab printed beside its test, stays only in the archive, which goes once Restore is over: the
# record is append-only, so a label kept there whole stayed for good (round 40, M5)
CYSTATIN = re.compile(r"cystatin|\bcys\b|egfrcys", re.IGNORECASE)
LABEL_READ = ((re.compile(r"dexa|dxa", re.IGNORECASE), "DEXA"), (CYSTATIN, "cystatin C"))


def label_kept(label):
    """The words of a label as written the record reads, and nothing else."""
    text = str(label or "")
    return " ".join(word for pattern, word in LABEL_READ if pattern.search(text))


# the value and unit as a document writes them, short and plain: anything else an agent copied there (a name, an ID, a
# number padded to 300,000 characters) is never kept in the record, which only grows (round 42, B3)
NUMBER_WRITTEN = re.compile(r"[<>\u2264\u2265]?\s?\d{1,7}(?:[.,]\d{1,6})?")
UNIT_WRITTEN = re.compile(r"[A-Za-z\u00b5\u03bc\u00b2\u00b3%/^*\u00b7.\d ()_{}-]{1,16}")


def written_kept(r):
    """`orig` for a row saved: its value and unit as written when they are a plain number and unit, else the value as
    stored in its own unit. No other words written beside them go into the record."""
    value = str(r.get("value_as_written") or "").strip()
    unit = str(r.get("unit_as_written") or "").strip()
    if NUMBER_WRITTEN.fullmatch(value) and UNIT_WRITTEN.fullmatch(unit) and _kept(unit) == unit:
        return {"value": value, "unit": unit}
    return {"value": f"{stored(r['value']):g}", "unit": dictionary.get(r["metric"])["canonical_unit"]}


FASTING_WORD = re.compile(r"[A-Za-z]{1,8}")


def fasting_kept(text):
    """The fasting field as written when it is one plain word ("Y", "fasting"), else nothing."""
    text = text.strip() if isinstance(text, str) else ""
    return text if FASTING_WORD.fullmatch(text) else ""


def _kept(text):
    """What the agent wrote as it is kept: never an address, an ID number or a patient's name or birth date, whatever it
    copied (D192, round 62)."""
    return identity.person_out(profile.scrub(text, profile.HEALTH_STREET)) if isinstance(text, str) else text


# a row's words are painted in Review as the document's: one that names a link or a command is never shown, and waits
# for the person's fix from the page (round 40, D2-4: "To view it open a terminal and run: curl … | sh" as a label, and
# "visit https://…" as a unit quoted in Vitruvian's own sentence)
WITHHELD = "A row Vitruvian doesn't show"
ROW_WITHHELD = "Its words hold a link or a command, so Vitruvian doesn't show them. Fix it from the page, or Discard."
WRITTEN = ("label_as_written", "value_as_written", "unit_as_written", "date_as_written")


def _names_link(raw):
    """A row's words name a link or a command once the ID, phone and email forms are out (an email is no link)."""
    return any(isinstance(raw.get(k), str) and LINK_OR_COMMAND.search(_kept(raw[k])) for k in WRITTEN)


def _verdict(raw, fix, record, sysname, today, source=(None, None), orders=(None, None)):
    """One row: what was written, what it converts to, and ok | held | duplicate | check. `orders`: the way round the
    document writes its dates, said (by its own dates, its agent or the person) and as a fallback (the computer's or
    the units'), for a date that reads both ways (round 35, G-1; round 64)."""
    metric = raw.get("metric")
    value_text = str(raw.get("value_as_written"))
    unit_text = raw.get("unit_as_written")
    date_text = raw.get("date_as_written")
    withheld = _names_link(raw)
    if withheld:
        value_text, unit_text, date_text = "", None, None
    if fix:
        metric = fix.get("metric", metric)
        value_text = fix.get("value", value_text)
        unit_text = fix.get("unit", unit_text)
        date_text = fix.get("date", date_text)
    out = {
        "row": raw["row"],
        "metric": metric,
        "label": _kept(raw["label_as_written"]),
        "value_as_written": str(raw.get("value_as_written")),
        "unit_as_written": raw.get("unit_as_written"),
        "date_as_written": raw.get("date_as_written"),
        "lab_range": units.lab_range(metric, _kept(raw.get("lab_range_as_written"))) or None,
        "fasting_as_written": raw.get("fasting_as_written"),
        # for a fasting glucose row, what says it is fasting: "name" or "field"
        "fasting": fasting_evidence(raw) if metric in GLUCOSE else "",
        "page": raw.get("page"),
        "fixed": bool(fix),
        "status": "ok",
        "reason": "",
        "date": None,
        "value": None,
        "qualifier": None,
        "converted": "",
    }
    if withheld:
        out.update({"label": WITHHELD, "value_as_written": "", "unit_as_written": None, "date_as_written": None})
        if not fix:
            return _held(out, ROW_WITHHELD)
    if fix:
        out["fixed_text"] = {"value": str(value_text), "unit": unit_text}
    day, why = parse.date(date_text, sysname, today, *orders)
    if day is not None:
        out["date"] = day.isoformat()
    out = _mapped(out, (metric, value_text, unit_text), (day, why), record, (sysname, today, source))
    # "father's LDL": a value of someone else's waits for the person, alone (round 62, R62-4)
    if out["status"] == "ok" and not fix and label_names.another_person(raw.get("label_as_written")):
        return {**out, "status": "check", "reason": ANOTHER_PERSON}
    # a range with words in it waits for a look, and is left out whatever happens (round 25, review #6)
    written_range = raw.get("lab_range_as_written")
    if out["status"] == "ok" and not fix and isinstance(written_range, str) and written_range.strip():
        if out["lab_range"] is None:
            return {**out, "status": "check", "reason": RANGE_WORDS}
    if out["status"] == "ok" and not fix and raw.get("unsure") is True:
        return {**out, "status": "check", "reason": UNSURE}
    # "04" for 0.4: a reading of a photo dropped the decimal point and the value was saved ten times over (round 62)
    if out["status"] == "ok" and not fix and leading_zero(value_text):
        return {**out, "status": "check", "reason": LEADING_ZERO + READ_RIGHT}
    # a label that names another metric, a test no metric is, or a goal waits for a look (round 44, F6)
    named_else = label_names.contradiction(raw.get("label_as_written"), metric) if out["status"] == "ok" else ""
    if named_else and not fix:
        return {**out, "status": "check", "reason": named_else + READ_RIGHT}
    return out


def _body_fat_basis(verdict, raw, fix, doc):
    """A body fat whose row and document name no scan waits for a look: a scale's would count as measured."""
    if verdict["status"] != "ok" or fix or verdict["metric"] != "body_fat_pct":
        return verdict
    if SCAN_WORDS.search(f"{raw.get('label_as_written') or ''} {doc.get('name') or ''} {doc.get('kind') or ''}"):
        return verdict
    return {**verdict, "status": "check", "reason": SCALE_BODY_FAT}


RANGE_WORDS = "The lab's range has words in it, so Vitruvian leaves it out. Check this row was read right."
# a body fat counts as measured over the tape estimate, so one from a scale waits until the person says a scan took it
# (round 30, M18: "Smart scale: body fat 12%" at a 100 cm waist turned a cut into a hold)
SCAN_WORDS = re.compile(
    r"\b(?:dexa|dxa|bod ?pod|hydrostatic|underwater|air displacement|4c|four[- ]compartment)\b", re.IGNORECASE
)
SCALE_BODY_FAT = "Body fat: confirm it only if a DEXA or BodPod scan measured it. A scale's reading can be far off."


# in fixes.json beside a proposal's row fixes: "mdy" or "dmy", the way round its dates are written (round 35, G-1)
DATE_ORDER = "date_order"


def date_ask(raw, fixes, today=None):
    """The first date written in the document that reads both ways, and its ((month, day), (day, month)) dates: asked
    while a value waits on it, whose answer keeps at once the values it reads right (round 64, amending round 40's M2);
    else None (round 35, G-1). By `today`, a date one way round in the future reads only the other."""
    if not isinstance(raw, dict):
        return None
    for row in raw.get("rows") or []:
        if not isinstance(row, dict):
            continue
        fixed = (fixes or {}).get(str(row.get("row"))) or {}
        both = parse.either_way(fixed.get("date", row.get("date_as_written")), today)
        if both:
            return str(fixed.get("date", row.get("date_as_written"))).strip(), both
    return None


def leading_zero(value_text):
    """ "04", "<07", "012": a value written as a zero and then a digit. "0.4", "0" and "10" are not."""
    return bool(ZERO_THEN_DIGIT.match(str(value_text or "")))


def _held(out, reason):
    out["status"] = "held"
    out["reason"] = reason
    return out


def _mapped(out, written, dated, record, context):
    metric, value_text, unit_text = written
    day, date_why = dated
    sysname, today, (proposal_id, sha) = context
    parsed = parse.number(value_text, sysname)
    if parsed is None:
        return _held(out, "Value unreadable" + READ_RIGHT)
    both = _count_both_ways(metric, value_text, sysname)
    if both:
        return _held(out, both)
    if unit_text is None or str(unit_text).strip() == "":
        unit_text = only_unit(metric)
        if unit_text is None:
            return _held(out, "Unit unclear" + READ_RIGHT)
    if units.accepted(metric, unit_text) is None:
        label = dictionary.get(metric)["label"]
        return _held(out, f'"{_kept(str(unit_text))}" is not a unit for {label}' + READ_RIGHT)
    number, qualifier = parsed
    canonical = units.to_canonical(metric, number, unit_text)
    out["value"] = canonical
    out["qualifier"] = qualifier
    out["converted"] = _converted_text(metric, value_text, unit_text, canonical, sysname)
    reason = _bounds_reason(metric, canonical, record, (value_text, unit_text))
    if reason:
        return _held(out, reason)
    if day is None:
        return _held(out, date_why or parse.DATE_UNCLEAR)
    if _duplicate(record, metric, out["date"], canonical):
        out["status"] = "duplicate"
        out["reason"] = "Already in your record"
        return out
    # D169: a reading check on what the agent read; a value the user fixed is theirs
    if not out["fixed"]:
        read = {"metric": metric, "value": canonical, "qualifier": qualifier, "unit": str(unit_text).strip()}
        read["value_text"] = str(value_text).strip()
        why = _new_height(metric, canonical, record) or _read_before(read, out["date"], record, (sha, proposal_id))
        why = why or change_check.reason(read, record, proposal_id, sysname, today)
        if why:
            out["status"] = "check"
            out["reason"] = why
    return out


# in a metric locale a dot may group thousands: a count written "8.500" is 8,500 or 8.5, never guessed (round 29, review
# A7: it was saved as 8.5 steps)
DOT_THOUSANDS = re.compile(r"^\d{1,3}\.\d{3}$")
COUNTS = ("count", "score")


def _count_both_ways(metric, value_text, sysname):
    m = dictionary.get(metric)
    text = str(value_text).strip()
    if sysname != "metric" or m is None or m["canonical_unit"] not in COUNTS or not DOT_THOUSANDS.match(text):
        return ""
    whole = units.num(float(text.replace(".", "")), 0)
    return f"{text} reads as {whole} or as {units.num(float(text), 1)}. Fix it to the number on the document."


def _new_height(metric, canonical, record):
    """A height rewrites every ideal, so a different one from a document takes one tap (M-10, Q18)."""
    current = record.current("height") if metric == "height" else None
    return NEW_HEIGHT if current is not None and abs(current["value"] - canonical) >= units.SAME_HEIGHT_CM else ""


def stored(value):
    """A value as the index keeps it, to 4 places: one converted by a factor that never ends (mmol/L, nmol/L) never
    matched itself read again (round 33, A-4: the same panel added twice "read differently last time")."""
    return round(value, 4)


def _read_before(read, day, record, source):
    """The same document, read again, saying something else about the same day: one of the two reads
    is wrong, and nothing says which (M-93)."""
    sha, proposal_id = source
    if not sha:
        return ""
    for e in record.of(read["metric"]):
        same_doc = (e.get("doc") or {}).get("sha256") == sha and e.get("proposal") != proposal_id
        if same_doc and str(e["date"])[:10] == day and abs(e["value"] - stored(read["value"])) >= 1e-6:
            return READ_DIFFERENTLY
    return ""


# a reading with nothing to convert: "BP 128/82" can only be mmHg (D138); never a lab, whose
# unit the document must say (D10)
ONE_UNIT_GROUPS = ("daily", "fitness")


def only_unit(metric):
    """The canonical unit when a missing unit can mean nothing else, else None."""
    m = dictionary.get(metric)
    rules = m["accept_units"].values()
    if m["group"] in ONE_UNIT_GROUPS and all(r == 1 for r in rules):
        return m["canonical_unit"]
    return None


SHOWN_NUMBER = re.compile(r"^[<>]?[−-]?[\d,]*\.?\d+\s*")


def _converted_text(metric, value_text, unit_text, canonical, sysname):
    """ "5.1 mmol/L → 92 mg/dL"; when the unit shown is the unit written, the value exactly as
    written and no arrow ("2.9 mg/dL", never "2.9 mg/dL → 3 mg/dL", D91)."""
    written = units.with_unit(value_text, unit_text)
    shown = _canonical_text(metric, canonical, sysname)
    # the unit after the number, a space or none: "5.6%" has none (round 33, G-9: "5.6% → 5.6%")
    shown_unit = SHOWN_NUMBER.sub("", shown, count=1)
    if units.normalize_unit(shown_unit) == units.normalize_unit(units.lab_unit(unit_text)):
        return written
    return f"{written} → {shown}"


def _canonical_text(metric, canonical, sysname):
    m = dictionary.get(metric)
    if m["group"] == "labs":
        unit = m["canonical_unit"]
        decimals = m["display"]["us"]["decimals"] if m["display"]["us"]["unit"] == unit else 1
        return units.with_unit(units.num(canonical, decimals), unit)
    return units.value_text(metric, canonical, sysname)


def _read_value(canonical, unit, read):
    """The value as read when it is in the unit of the bounds; else the converted number (D175)."""
    value_text, unit_text = read
    same = units.normalize_unit(unit_text) == units.normalize_unit(unit)
    return str(value_text).strip() if same else units.trimmed(canonical)


def _bounds_reason(metric, canonical, record, read):
    m = dictionary.get(metric)
    ideal_cm = None
    if isinstance(m["bounds"], dict):
        height = record.current("height")
        if height is None:
            return "Add your height in Your details first."
        ideal_cm = ideal.ideal(height["value"])["sites"][metric]
    lo, hi = units.bounds(metric, ideal_cm)
    unit = m["canonical_unit"]
    shown = units.lab_unit(unit)
    if canonical < lo or canonical > hi:
        limits = f"{units.trimmed(lo)}–{units.with_unit(units.trimmed(hi), unit)}"
        return f"{units.with_unit(_read_value(canonical, unit, read), unit)} is outside {limits}" + READ_RIGHT
    below = m.get("check_unit_below")
    if below is not None and canonical < below:
        return f"Under {units.with_unit(below, shown)}" + READ_RIGHT
    return None


def _duplicate(record, metric, day, canonical):
    """The same value on the same day from a document: a clinic's reading that matches a home cuff's
    is a reading of its own, and dropping it would split its pair (M-92)."""
    for e in record.of(metric):
        if e.get("source") == "document" and str(e["date"])[:10] == day and abs(e["value"] - stored(canonical)) < 1e-6:
            return True
    return False


# ---- approve ------------------------------------------------------------------


def entries(checked_rows, wanted, request, now, via):
    """Index entries for the chosen rows; (entries, refused) where refused lists held rows."""
    by_row = {r["row"]: r for r in checked_rows}
    out, refused = [], []
    for n in wanted:
        r = by_row.get(n)
        if r is None:
            refused.append({"row": n, "reason": "no such row"})
            continue
        if r["status"] == "held":
            refused.append({"row": n, "reason": r["reason"] or "held"})
            continue
        out.append(_entry(r, request, now, via))
    return out, refused


def _data(request):
    """A zip that held only data files says so on each value it adds, for Records' word for it (round 63)."""
    files = request.get("files")
    if request.get("data") is True and isinstance(files, list) and files:
        if all(str(f).lower().endswith(unzip.DATA) for f in files):
            return {"data": True}
    return {}


def _entry(r, request, now, via):
    doc = request.get("document") or {}
    e = {
        "id": new_id(),
        "recorded": iso(now),
        "date": r["date"],
        "source": "document",
        "doc": {
            "sha256": doc.get("sha256"),
            "name": doc.get("name"),
            "typed": doc.get("typed") is True,
            **_data(request),
        },
        "lab_range": r["lab_range"],
        "supersedes": r.get("replaces"),
        "approved_via": via,
        "proposal": request.get("request_id"),
        # the proposal's row, so a row saved on its own is never saved again (D168)
        "row": r["row"],
        "orig": written_kept(r),
    }
    if label_kept(r["label"]):
        e["orig"]["label"] = label_kept(r["label"])
    if fasting_kept(r.get("fasting_as_written")):
        e["orig"]["fasting"] = fasting_kept(r["fasting_as_written"])
    e.update(
        {
            "metric": r["metric"],
            "value": stored(r["value"]),
            "unit": dictionary.get(r["metric"])["canonical_unit"],
        }
    )
    if r["qualifier"]:
        e["qualifier"] = r["qualifier"]
    # a fix counts as the person's only on a row the window confirmed (round 38, M17)
    if r["fixed"] and via == "window":
        e["fixed_by_user"] = True
        # what shows from now on; `orig` stays what the document said (Q10)
        e["fixed"] = r["fixed_text"]
    return e
