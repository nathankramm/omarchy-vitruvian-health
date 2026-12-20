"""The Health and Records views of the card (§9.4), built from the record, and the values that wait on their Records
line (round 64)."""

import datetime as dt
import os
import re

from . import (
    added_files,
    changelog,
    checkin,
    daily,
    dictionary,
    health_files,
    held_imports,
    ideal,
    intake,
    jobs,
    night_zone,
    notes,
    parse,
    picker,
    proposal,
    retest,
    units,
    xdg,
)
from . import store as store_mod
from .card import DASH, due_text
from .clock import day_of
from .record import PRIORITY, Record, priority, written

DAILY = ("resting_hr", "hrv_sdnn", "hrv_rmssd", "sleep_total", "steps")
# a row says its status only when it needs a look: held or already recorded (D102)
STATUS_TEXT = {"ok": "", "held": "", "duplicate": "Already in your record", "check": ""}
# a waiting value ✓ keeps as it is; Keep all when two or more can (D173, D174; round 64: every one of them)
SAVABLE = ("ok", "check")
KEEP_ALL = "Keep all"
VIEW = "View \u203a"
# a Daily row with no reading in 30 days says why it has no average: one day alone is never judged (D166, D514)
NO_AVERAGE = "No data in 30 days"
# a proposal that is not readable: the engine's reasons stay with the agent (D175)
UNREADABLE = "Your agent's reply could not be read. Remove it and add the document again."


def daily_rows(v):
    """Each daily metric's 30-day mean, the date of its newest reading and its ideal (D166: no
    latest value; a single day invites the one-day judging D164 ruled out)."""
    rows = []
    for mid in DAILY:
        if v.record.current(mid) is None:
            continue
        j = daily.judged(v.record, mid, v.today)
        mean = j["mean"]
        rows.append(
            {
                "id": mid,
                "label": dictionary.get(mid)["label"],
                "mean30": units.value_text(mid, mean, v.sys) if mean is not None else NO_AVERAGE,
                "date": newest_date(v, (mid,)),
                # D164: the ideal, judged on the 30-day mean; HRV is "Your own trend" (met null), its
                # latest-against-mean words in the brief only (D165)
                "ideal": j["ideal"],
                "met": j["met"],
                "flag": False,
                # an HRV past twice its 30-day window: its date takes the attention color (D185, round 25)
                "old": mid in retest.HRV and retest.is_old(v.record.current(mid)["date"], v.today, retest.HRV_DAYS),
            }
        )
    bp = _bp_row(v)
    if bp:
        rows.append(bp)
    return rows


# one Daily row stands for both blood-pressure metrics
ROW_METRICS = {"bp": ("bp_systolic", "bp_diastolic")}
# Daily with no reading in 30 days says how new its newest is, and where more comes from (round 72, the owner's words)
NEWEST = "Newest data is from {day}."
ADD_LINK = "Add \u203a"


def newest_date(v, mids):
    """The day of the row's newest reading, as Fitness and Labs date theirs (D166); a night's says its time zone
    when that isn't the computer's own on that day (D452)."""
    newest = max((e for e in (v.record.current(m) for m in mids) if e), key=lambda e: day_of(e["date"]))
    return night_zone.dated(v.date(day_of(newest["date"])), newest)


def daily_newest(v, rows):
    """{text, link} when Daily has rows and none has a reading in the last 30 days, else None: a row with one says
    its own average, and with no daily data at all the section's empty line stands."""
    if not rows or any(r["mean30"] != NO_AVERAGE for r in rows):
        return None
    entries = [v.record.current(m) for r in rows for m in ROW_METRICS.get(r["id"], (r["id"],))]
    newest = max(day_of(e["date"]) for e in entries if e)
    return {"text": NEWEST.format(day=v.date(newest)), "link": ADD_LINK}


def latest_text(v, row_id):
    """A Daily row's latest reading as text: the brief carries it, Health does not (D166)."""
    if row_id == "bp":
        s, d = v.record.current("bp_systolic"), v.record.current("bp_diastolic")
        return _bp_pair(s["value"] if s else None, d["value"] if d else None)
    return units.value_text(row_id, v.record.current(row_id)["value"], v.sys)


def _bp_pair(a, b):
    left = units.num(a, 0) if a is not None else "–"
    right = units.num(b, 0) if b is not None else "–"
    return f"{left}/{right} mmHg"


def daily_doctor_lines(v):
    """D164: a resting heart rate at or below 30 bpm on average says "Consider checking with your doctor."; the plan
    still runs (not a stop flag)."""
    line = daily.judged(v.record, "resting_hr", v.today)["doctor"]
    return [line] if line else []


def no_fat_to_lose(v):
    """The waist or body fat at or under its ideal, or neither known: weight coming off is then no cut (round 63)."""
    waist = next((r for r in v.body.get("tape") or [] if r["id"] == "waist"), None)
    fat = (v.body.get("gaps") or {}).get("fat_to_lose_kg")
    if waist is None and fat is None:
        return True
    return (waist is not None and waist["gap_cm"] <= 0) or (fat is not None and fat <= 0)


def health_lines(v, iso=False):
    """The doctor lines, each with its id, in Health's order: the card, the brief and the Plan tab
    all read this one list, so what shows beside a plan is what Body and Health show (D177). `iso`: the brief's
    dates (D163)."""
    high = notes.bp_high_note(v.record, v.today, v.sys, iso)
    out = [{"id": "high_blood_pressure", "text": high}] if high else []
    if notes.bp_note(v.record, v.today):
        out.append({"id": "blood_pressure", "text": notes.BP_NOTE})
    if notes.weight_loss_note(v.record, v.today, no_fat_to_lose(v)):
        out.append({"id": "weight_loss", "text": notes.WEIGHT_NOTE})
    kidney = kidney_line(v, iso)
    if kidney and not _stopped(v, "egfr", iso):
        out.append({"id": "kidney", "text": kidney})
    out += gate_lab_lines(v, iso)
    return out + [{"id": "resting_hr", "text": line} for line in daily_doctor_lines(v)]


def _stopped(v, lab, iso):
    """The lab's stop is in force and says to see a doctor already: one doctor line a lab."""
    from . import lab_stops  # it reads these lines, so it is imported here, not at the top

    return any(mid == lab for mid, _ in lab_stops.lines(v, iso))


# a gate lab outside the range its report printed, or its fallback (D273): the brief's own note says to refer to a
# doctor ("Outside the lab's range: refer to a doctor", data/sources.json), so the window says it too (round 33, M10:
# hemoglobin 7.4 showed only its row). The lab's range, no new number
GATE_LAB_DIRECTIONS = {"hemoglobin": ("under",), "tsh": ("under", "over")}


def gate_lab_lines(v, iso=False):
    """[{id, text}]: "Hemoglobin 7.4 g/dL on Nov 10, under the lab's range. Consider checking with your doctor." """
    from . import brief  # the brief reads these lines, so it is imported here, not at the top

    out = []
    for lab, directions in GATE_LAB_DIRECTIONS.items():
        entry = latest_lab(v.record, lab)
        status = brief.range_status(entry) if entry is not None else ""
        if status not in directions or _stopped(v, lab, iso):
            continue
        day = day_of(entry["date"])
        when = day.isoformat() if iso else units.date_text(day, v.sys, v.today)
        said = brief.lab_written(entry)
        name = dictionary.get(lab)["label"]
        out.append({"id": lab, "text": f"{name} {said} on {when}, {status} {_range_named(entry)}. {notes.SOFT_DOCTOR}"})
    return out


def _range_named(entry):
    """ "the lab's range" only for one the report printed; Vitruvian's own is named with its figure (round 35, A-5:
    "over the lab's range" was said of a report that printed none, beside its empty range column)."""
    from . import brief

    if brief.range_source(entry) == "fallback":
        return f"the usual range, {brief.fallback_range(entry['metric'])['text']}"
    return "the lab's range"


# an eGFR under 30 (G4–G5) goes to a kidney specialist (KDIGO 2024 practice point 5.1.1; KDIGO 2012 recommendation
# 5.1.1; Chen et al., JAMA 2019): "See your doctor soon.", where 14 read as softly as 59 (round 30, M5)
KIDNEY_SOON_BELOW = 30
EGFR_UNIT = "mL/min/1.73 m\u00b2"


def kidney_line(v, iso=False):
    """The latest eGFR under 30, as the lab wrote it: "eGFR 14 mL/min/1.73 m² on Nov 3. See your doctor soon." A
    ">15" may be under it, so it says so too, as the kidney cap reads it (D163)."""
    egfr = latest_lab(v.record, "egfr")
    if egfr is None:
        return None
    value, qualifier = egfr["value"], egfr.get("qualifier")
    under = value < KIDNEY_SOON_BELOW
    if qualifier == ">":
        under = value + 1 < KIDNEY_SOON_BELOW
    elif qualifier in ("<", "<=", "≤"):
        under = value <= KIDNEY_SOON_BELOW  # "<30" is under 30 (round 35, A-6), as the kidney cap reads "<60"
    if not under:
        return None
    day = day_of(egfr["date"])
    when = day.isoformat() if iso else units.date_text(day, v.sys, v.today)
    said = f"{qualifier or ''}{units.num(value)}"
    return f"eGFR {said} {EGFR_UNIT} on {when}. {notes.SOON}"


def stop_line(v):
    from . import lab_stops

    stop = notes.bp_stop(v.record, v.today, v.sys)
    return ([stop] if stop else []) + [line for _, line in lab_stops.lines(v)]


def line_text(lines, *ids):
    return [n["text"] for n in lines if n["id"] in ids]


def daily_flags(v):
    flag = daily.judged(v.record, "sleep_total", v.today)["soft_flag"]
    shared = [shared_line(v, mid) for mid in SHARED]
    return ([flag] if flag else []) + [line for line in shared if line]


# the daily metrics a day's value of is one device's: on a day two report, the device with more days of it counts
# (record.standing). HRV's 30 days are one device's already (daily.readings_30)
SHARED = ("resting_hr", "sleep_total", "steps")


def _a_device(e):
    """A day's value an import read from a named device or app."""
    return bool(e.get("source_name")) and priority(e) == PRIORITY["apple_health"]


def shared_line(v, mid):
    """ "On days WHOOP and Apple Watch both report resting heart rate, WHOOP's counts.", where two devices reported
    one day in the last 30; else "". A second device moved resting heart rate from 60 to 57 bpm and sleep by 22
    minutes with nothing said (round 38, G-8)."""
    days = {}
    for e in v.record.of(mid):
        if _a_device(e) and 0 <= (v.today - day_of(e["date"])).days < daily.MEAN_DAYS:
            days.setdefault(day_of(e["date"]), set()).add(e["source_name"])
    shared = set().union(*(names for names in days.values() if len(names) > 1))
    if not shared:
        return ""
    first = max(shared, key=lambda name: v.record.ranks.get((mid, name), (0, "")))
    what = dictionary.get(mid)["label"].lower()
    lead = held_imports.shown_source(first)
    if len(shared) > 2:
        return f"On days more than one device reports {what}, {lead}'s counts."
    other = held_imports.shown_source(next(name for name in sorted(shared) if name != first))
    return f"On days {lead} and {other} both report {what}, {lead}'s counts."


def _bp_row(v):
    if v.record.current("bp_systolic") is None and v.record.current("bp_diastolic") is None:
        return None
    js = daily.judged(v.record, "bp_systolic", v.today)
    jd = daily.judged(v.record, "bp_diastolic", v.today)
    ms, md = js["mean"], jd["mean"]
    return {
        "id": "bp",
        "label": "Blood pressure",
        "mean30": _bp_pair(ms, md) if (ms is not None or md is not None) else NO_AVERAGE,
        "date": newest_date(v, ROW_METRICS["bp"]),
        # both numbers count (D164): met only when both 30-day means are under their ideals
        "ideal": daily.bp_ideal_text(),
        "met": None if js["met"] is None or jd["met"] is None else (js["met"] and jd["met"]),
        # under a stop, or with the 30-day average itself over it, the average takes the attention color (round 25)
        "flag": notes.bp_stop(v.record, v.today, v.sys) is not None or notes.over_stop(ms, md),
        "old": False,
    }


# starts the fitness check-in now; the next date follows it, dimmed (D155)
FITNESS_BUTTON = "Start fitness tests"


def fitness_rows(v):
    """Every fitness test (D155: none is hidden); an unmeasured value is a dash, as on the Body
    view. No evidence hedge on any ideal (D134): the README and Definitions carry the evidence."""
    rows = []
    for mid in dictionary.ids_in("fitness"):
        m = dictionary.get(mid)
        last = v.record.current(mid)
        ideal_text = units.value_text(mid, dictionary.ideal_value(mid, ideal.MALE), v.sys)
        rows.append(
            {
                "id": mid,
                "label": m["label"],
                "latest": units.value_text(mid, last["value"], v.sys) if last else DASH,
                "measured": last is not None,
                "ideal": ideal_text,
                "date": v.date(day_of(last["date"])) if last else "",
                "old": bool(last) and retest.is_old(last["date"], v.today, retest.FITNESS_DAYS),
            }
        )
    return rows


def fitness_footnotes(rows):
    """Under the table, for the rows shown: where an unmeasured value comes from ("VO\u2082 max
    comes from a watch or a lab test."). Never an evidence hedge (D134)."""
    shown = [(r, dictionary.get(r["id"])) for r in rows]
    return [f"{m['label']} {comes_from(m)}." for r, m in shown if m.get("source_note") and not r["measured"]]


def comes_from(m):
    """ "comes from a watch or a lab test", from the dictionary's source note."""
    note = m["source_note"]
    return f"comes {note[0].lower()}{note[1:]}"


# D163: an eGFR from cystatin C (alone or with creatinine) beats a creatinine one on the same date
def is_cystatin(entry):
    return bool(proposal.CYSTATIN.search(str((entry.get("orig") or {}).get("label") or "")))


def latest_lab(record, mid):
    """A lab's latest entry; on the latest day an eGFR labeled cystatin C wins (D163)."""
    rows = record.of(mid)
    if not rows:
        return None
    same_day = [e for e in rows if day_of(e["date"]) == day_of(rows[-1]["date"])]
    if mid == "egfr":
        same_day = [e for e in same_day if is_cystatin(e)] or same_day
    return same_day[-1]


def lab_rows(v):
    """Latest per lab metric, exactly as the document wrote it (§6.10 step 7)."""
    rows = []
    for mid in dictionary.ids_in("labs"):
        last = latest_lab(v.record, mid)
        if last is None:
            continue
        shown = written(last)
        rows.append(
            {
                "id": mid,
                "label": dictionary.get(mid)["label"],
                # the value with its unit, one spelling per unit; the number as written (D174)
                "text": units.with_unit(as_written(last, shown), str(shown.get("unit") or last["unit"])),
                "date": v.date(day_of(last["date"])),
                "old": retest.is_old(last["date"], v.today, retest.LAB_DAYS),
                "lab_range": units.range_text(units.lab_range(mid, last.get("lab_range"))),
            }
        )
    return rows


def as_written(entry, orig):
    """The value as the document wrote it; a qualifier is kept if the text lost it."""
    written = str(orig.get("value", units.num(entry["value"], 1)))
    qualifier = entry.get("qualifier") or ""
    if not qualifier or written.lstrip().startswith(("<", ">", "\u2264", "\u2265")):
        return written
    return qualifier + written


def fitness_status(v):
    """One button and one line under the Fitness table (D73, D173, D185). Every row dates itself, so only
    the due date is said: it shows nowhere else (D180)."""
    fit = checkin.fitness_due(v.record, v.today)
    text = "No fitness tests yet" if fit["last"] is None else due_text(v, fit)
    return {"text": text, "due": fit["due"], "button": FITNESS_BUTTON}


def health_view(v):
    """No import line at the foot: every row carries its date and Records lists imports (D173)."""
    rows_daily = daily_rows(v)
    rows_fitness = fitness_rows(v)
    lines = health_lines(v)
    return {
        "daily": rows_daily,
        "fitness": rows_fitness,
        "fitness_footnotes": fitness_footnotes(rows_fitness),
        "fitness_status": fitness_status(v),
        "labs": lab_rows(v),
        # the stop line first: Health showed "185/122 mmHg" with nothing beside it (round 25, review #3)
        "notes": stop_line(v)
        + line_text(lines, "high_blood_pressure", "blood_pressure", "kidney", "hemoglobin", "tsh", "resting_hr"),
        # a neutral line under the Daily table: sleep at 9 h or more on average (D164)
        "daily_flags": daily_flags(v),
        "daily_newest": daily_newest(v, rows_daily),
    }


# ---- Records, and what waits on its line ------------------------------------------


def unread_text(n):
    """ "1 line of your record can't be read and is left out.", or "". The file itself is never changed."""
    if not n:
        return ""
    return f"{changelog.plural(n, 'line')} of your record can't be read and {'is' if n == 1 else 'are'} left out."


def records_view(v):
    """What was added, as a changelog grouped by kind, each document with Remove (D167, D173), and the one whose values
    wait on its own line, with them beneath it (round 64)."""
    groups = changelog.groups(v, _waiting_line(v))
    return {
        "groups": groups,
        # nothing live: "Nothing added yet" (a document removed this session still shows)
        "empty": not any(g["live"] for g in groups),
        # lines of index.jsonl that can't be read are left out and counted; this says so (round 29, review B9)
        "unread": unread_text(v.unread_lines),
        # as a person reads it, "~/.local/share/vitruvian" under the home folder: painted whole (round 46b)
        "folder": store_mod.shown_path(v.env, v.store.path),
        # D171: the record as Markdown for an agent, or as a PDF
        "export": {"copy": "Copy for your agent", "pdf": "Save PDF"},
    }


def _pending(v):
    """(the agent's proposal, its request, its fixes, the check, the rows still waiting) for the Add whose values wait,
    or None. A row the person dropped waits no more."""
    if not v.store.has("proposal.json") or jobs.stopped(v.store):
        return None
    raw = v.store.read_json("proposal.json", agent_written=True)
    request = jobs.read_request(v.store)
    fixes = (v.store.read_json("fixes.json") or {}).get((request or {}).get("request_id", ""), {})
    checked = proposal.check(raw, request, fixes, v.record, v.sys, v.today)
    # rows saved on their own are in the record already; the rest wait here (D168)
    saved = intake.saved_rows(v.record.all, (request or {}).get("request_id", ""))
    left = [r for r in intake.unsaved(checked.rows, saved) if r["row"] not in intake.dropped(fixes)]
    return raw, request, fixes, checked, left


def _waiting_line(v):
    """The document whose values wait, as its Records line, or None: with values to check, or a reply that could not
    be read, and only an Add's."""
    pending = _pending(v)
    if pending is None:
        return None
    _, request, _, checked, left = pending
    if (checked.ok and not left) or not isinstance(request, dict) or not request.get("request_id"):
        return None
    saved = changelog.adds(v.record).get(request["request_id"], [])
    return changelog.waiting_line(v, request, left, saved, view_text(v.store, request))


def stored_copy(store, request):
    """The stored copy of the document an Add sent, docs/<sha256>.<ext>, found by its sha256 wherever the folder is now,
    or None: a typed note has none to view, and a zip's files are gone once its job ends."""
    doc = (request.get("document") if isinstance(request, dict) else None) or {}
    sha = str(doc.get("sha256") or "")
    folder = store.p("docs")
    if doc.get("typed") or not COPY_SHA.match(sha) or not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.startswith(sha + ".") and os.path.isfile(path) and not os.path.islink(path):
            return path
    return None


COPY_SHA = re.compile(r"^[0-9a-f]{64}$")


def view_text(store, request):
    return VIEW if stored_copy(store, request) else ""


def held(v):
    """The values that wait, painted under their document's Records line, else the days an import holds under its
    source's line (round 29), or None (round 64: no screen of their own)."""
    pending = _pending(v)
    if pending is None:
        return held_imports.held(v)
    raw, request, fixes, checked, left = pending
    if checked.ok and not left:
        return None
    doc = (request or {}).get("document") or {}
    rows = [_held_row(v, r) for r in left]
    return {
        "id": (request or {}).get("request_id", ""),
        "document": doc.get("name", ""),
        "source": "",
        "ok": checked.ok,
        "error_text": "" if checked.ok else UNREADABLE,
        "notes": intake.shown_note(raw.get("notes")) if isinstance(raw, dict) and "__error__" not in raw else "",
        "rows": rows,
        # asked only while a value waits on it: the answer reads them, and those that then read right are kept
        "date_ask": date_question(v, raw, fixes) if any(r["date_waits"] for r in rows) else None,
        "keep_all": KEEP_ALL if checked.ok and sum(r["savable"] for r in rows) >= 2 else "",
    }


def date_question(v, raw, fixes):
    """Asked once for the document: a date like 11/05/2026 is a real day both ways round, so every row held on it waits
    on one answer, never a typed date per row (round 35, G-1)."""
    asked = proposal.date_ask(raw, fixes, v.today)
    if asked is None:
        return None
    written, (mdy, dmy) = asked
    said = [units.date_text(d, v.sys) for d in (mdy, dmy)]
    return {
        "text": f"This document writes dates like {written}. Which is it?",
        "choices": [{"order": "mdy", "label": said[0]}, {"order": "dmy", "label": said[1]}],
    }


def _same_name(a, b):
    """Case, spaces and punctuation aside: "LDL-C" is "ldl c"."""
    squash = lambda t: "".join(ch for ch in t.lower() if ch.isalnum())  # noqa: E731
    return squash(a) == squash(b)


def held_name(label, m):
    """The row's name (D110): the label as written, and the mapped name only when it differs."""
    if m is None or _same_name(label, m["label"]):
        return label
    return f"{label} \u00b7 {m['label']}"


def glucose_why(r):
    """What makes it fasting, in words; never the document's raw code (D153, D163, D174)."""
    if r["fasting"] == "name":
        return "the test name says fasting"
    return "the report marks it fasting"


def fix_boxes(r, written_unit):
    """What the Fix boxes hold when they open: the value, unit and date the row now reads as, the last fix's where
    there is one, so a second fix keeps the first (round 30, H7: a corrected 37 went back to the misread 31)."""
    fixed = r.get("fixed_text") or {}
    return {
        "fix_value": str(fixed.get("value", r["value_as_written"])),
        "fix_unit": (fixed.get("unit") if "unit" in fixed else written_unit) or "",
        "fix_date": r.get("date") or "",
    }


def _held_row(v, r):
    written_unit = r["unit_as_written"] or ""
    m = dictionary.get(r["metric"])
    name = held_name(r["label"], m)
    # a fasting glucose row says what makes it fasting (D153)
    if r["metric"] in proposal.GLUCOSE:
        name = f"{r['label']} \u00b7 {m['label']} ({glucose_why(r)})"
    as_written = units.with_unit(r["value_as_written"], written_unit)
    return {
        "row": r["row"],
        "name": name,
        "as_written": as_written,
        "value_as_written": r["value_as_written"],
        "unit_as_written": written_unit,
        # the Fix boxes start from the last fix, never the misread value it corrected (round 30, H7)
        **fix_boxes(r, written_unit),
        "converted": r["converted"],
        # what the line paints: the value as converted where it was, else as written
        "value": r["converted"] or as_written,
        "date": v.date(r["date"]) if r["date"] else (r["date_as_written"] or ""),
        "lab_range": units.range_text(units.lab_range(r["metric"], r["lab_range"])),
        "status": r["status"],
        "status_text": _status_text(r),
        # ✓ keeps it as it is: a value to check, or one fixed to ok; a held one (unit unclear, out of bounds, no date)
        # is corrected or dropped
        "savable": r["status"] in SAVABLE,
        # a change-check row is one click to keep, or a correction (D169)
        "fixable": r["status"] in ("held", "check"),
        # waits on the document's one date question
        "date_waits": r["status"] == "held" and r["reason"] == parse.DAY_MONTH_UNCLEAR,
        # the Fix box's hint: one display spelling per unit, "mg/dL or mmol/L" (D174)
        "units_text": " or ".join(dict.fromkeys(units.lab_unit(u) for u in m["accept_units"])) if m else "",
    }


def _status_text(r):
    if r["status"] == "check":
        return r["reason"]
    # a held row has no status word, only what to check (D174)
    return r["reason"] if r["status"] == "held" else STATUS_TEXT[r["status"]]


def downloads_folder(env, store):
    """The person's Downloads, as user-dirs.dirs names it (round 29); in sample mode (the folder holds SAMPLE) the
    sample's own synthetic downloads/, never the user's (D66)."""
    if store.has("SAMPLE"):
        return store.p("downloads")
    return xdg.downloads(env)


# the list names health files only (D512), those not added yet first (round 72); the rest wait behind Show all files,
# newest first, with the files already added again. Five: Choose files… and a drop take any other (round 78, item 106)
LIST_LIMIT = 5
OTHERS_LIMIT = 20
# a PDF's text, a zip's or a CSV's first lines are read for the list this many times at most: past it, a file waits
# behind Show all files unread, so a folder of thousands never slows Add
MOST_READS = 40


def recent_docs(env, store, sysname, today):
    """The newest health files in the downloads folder (§7 recent-docs, D512), and the newest of the rest; with them,
    Choose files…'s picker (round 78). Read only. A folder that isn't there, or holds no health file, lists nothing, and
    Add a document shows no list."""
    folder = downloads_folder(env, store)
    # the list's heading names the folder it lists (D187)
    title = "Recent in " + store_mod.shown_path(env, folder)
    found_here = {"ok": True, "folder": folder, "title": title, **picker.offer(env)}
    try:
        names = os.listdir(folder)
    except OSError:
        return found_here | {"docs": [], "others": [], "unlisted": ""}
    unreadable, photos, found = 0, 0, []
    for name in names:
        path = os.path.join(folder, name)
        if not health_files.is_name_listable(name) or not os.path.isfile(path):
            continue
        # an iPhone's own photo format: a photo of a lab report is what Add a document asks for (round 33, G-12)
        if name.lower().endswith(HEIC):
            photos += health_files.recent(path, today)
            continue
        # a name that isn't UTF-8 can't reach the window and back: it is left out and counted, never the whole list
        # (round 26, review D9)
        if not _text(name):
            unreadable += 1
            continue
        found.append((os.path.getmtime(path), name, path))
    found.sort(reverse=True)
    fresh, added, others = _sorted_out(found, today, _added(store, today))
    docs = [_listed(f, sysname, today) for f in fresh]
    docs += [_listed(f, sysname, today, day) for f, day in added[: LIST_LIMIT - len(fresh)]]
    rest = [_listed(f, sysname, today) for f in others]
    unlisted = " ".join(t for t in (unlisted_text(unreadable), heic_text(photos)) if t)
    # no health file here: nothing listed, the rest never offered first (round 78)
    rest = rest if docs else []
    return found_here | {"docs": docs, "others": rest, "unlisted": unlisted}


def _sorted_out(found, today, added):
    """The newest health files not added yet; those added, each with the day it was (`added(path)`, or None); and the
    newest of the rest, the added ones among them. A file past MOST_READS reads is the rest's unread."""
    fresh, done, others, reads = [], [], [], 0
    for mtime, name, path in found:
        if len(fresh) == LIST_LIMIT or reads == MOST_READS and health_files.needs_read(name):
            others.append((mtime, name, path))
            continue
        reads += health_files.needs_read(name)
        if not health_files.is_health(path, name, today):
            others.append((mtime, name, path))
            continue
        day = added(path)
        if day is None:
            fresh.append((mtime, name, path))
        else:
            done.append(((mtime, name, path), day))
    # an added file is offered again under Show all files: a person may want it read again
    others = sorted(others + [f for f, _ in done], reverse=True)
    return fresh, done, others[:OTHERS_LIMIT]


def _added(store, today):
    """The day Vitruvian read a file, or None: from the record's documents and import runs, read once."""
    entries, _ = store.read_index()
    record = Record(entries, today)
    docs, runs = added_files.documents(record), added_files.imports(record, store)
    return lambda path: added_files.added_day(path, docs, runs)


def _listed(found, sysname, today, added=None):
    """A file's row: "Added Oct 20" in `added` once Vitruvian read it, in place of Add (round 72)."""
    mtime, name, path = found
    return {
        "name": name,
        "path": path,
        "modified": units.date_text(dt.date.fromtimestamp(mtime), sysname, today),
        "added": "Added " + units.date_text(added, sysname, today) if added else "",
    }


HEIC = (".heic", ".heif")
# what an iPhone saves a photo as: neither Vitruvian nor an agent reads it, and Settings saves the next as JPEG
HEIC_WAY = (
    "Vitruvian can't read HEIC. Take the photo again with Settings › Camera › Formats › Most Compatible, or take a "
    "screenshot of it, and add that."
)


def heic_text(count):
    if not count:
        return ""
    if count == 1:
        return "1 iPhone photo (HEIC) isn't listed. " + HEIC_WAY
    return f"{count} iPhone photos (HEIC) aren't listed. " + HEIC_WAY


def _text(name):
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def unlisted_text(count):
    if not count:
        return ""
    if count == 1:
        return "1 file isn't listed: its name isn't text Vitruvian can read. Rename it to add it."
    return f"{count} files aren't listed: their names aren't text Vitruvian can read. Rename them to add them."
