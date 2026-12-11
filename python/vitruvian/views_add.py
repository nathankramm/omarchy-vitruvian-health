"""The Health, Records and Review views of the card (§9.4), built from the record."""

import datetime as dt
import os

from . import (
    changelog,
    checkin,
    daily,
    dictionary,
    held_imports,
    ideal,
    intake,
    jobs,
    night_zone,
    notes,
    proposal,
    read_risk,
    retest,
    units,
    xdg,
)
from . import store as store_mod
from .card import DASH, due_text
from .clock import day_of
from .record import PRIORITY, priority, written

DAILY = ("resting_hr", "hrv_sdnn", "hrv_rmssd", "sleep_total", "steps")
# a row says its status only when it needs a look: held or already recorded (D102)
# an empty proposal: the agent read the document and found nothing to propose (D132)
NOTHING_FOUND = "Nothing Vitruvian tracks was found in this document."
STATUS_TEXT = {"ok": "", "held": "", "duplicate": "Already in your record", "check": ""}
# a review row Confirm saves as it is; Confirm all when two or more can (D173, D174)
SAVABLE = ("ok", "check")
CONFIRM_ALL = "Confirm all"
# a proposal that is not readable: the engine's reasons stay with the agent (D175)
UNREADABLE = "Your agent's reply could not be read. Discard it and add the document again."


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
                "mean30": units.value_text(mid, mean, v.sys) if mean is not None else DASH,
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


def newest_date(v, mids):
    """The day of the row's newest reading, as Fitness and Labs date theirs (D166); a night's says its time zone
    when that isn't the computer's own on that day (D452)."""
    newest = max((e for e in (v.record.current(m) for m in mids) if e), key=lambda e: day_of(e["date"]))
    return night_zone.dated(v.date(day_of(newest["date"])), newest)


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
        "mean30": _bp_pair(ms, md) if (ms is not None or md is not None) else DASH,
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
    }


# ---- Records and Review ---------------------------------------------------------


def unread_text(n):
    """ "1 line of your record can't be read and is left out.", or "". The file itself is never changed."""
    if not n:
        return ""
    return f"{changelog.plural(n, 'line')} of your record can't be read and {'is' if n == 1 else 'are'} left out."


def records_view(v):
    """What was added, as a changelog grouped by kind, each document with Remove (D167, D173), and the one waiting in
    Review on its own line (round 63)."""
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
    """(the agent's proposal, its request, its fixes, the check, the rows still waiting) for the Add waiting in Review,
    or None."""
    if not v.store.has("proposal.json") or jobs.stopped(v.store):
        return None
    raw = v.store.read_json("proposal.json", agent_written=True)
    request = jobs.read_request(v.store)
    fixes = (v.store.read_json("fixes.json") or {}).get((request or {}).get("request_id", ""), {})
    checked = proposal.check(raw, request, fixes, v.record, v.sys, v.today)
    # rows saved on their own are in the record already; the rest wait here (D168)
    saved = intake.saved_rows(v.record.all, (request or {}).get("request_id", ""))
    return raw, request, fixes, checked, intake.unsaved(checked.rows, saved)


def _waiting_line(v):
    """The document waiting in Review as its Records line, or None: with rows to confirm, and only an Add's."""
    pending = _pending(v)
    if pending is None:
        return None
    _, request, _, checked, left = pending
    if not checked.ok or not left or not isinstance(request, dict) or not request.get("request_id"):
        return None
    saved = changelog.adds(v.record).get(request["request_id"], [])
    return changelog.waiting_line(v, request, left, saved)


def review(v):
    """The review card for the pending proposal, else for the days an import holds (round 29), or None."""
    pending = _pending(v)
    if pending is None:
        return held_imports.review(v)
    raw, request, fixes, checked, left = pending
    doc = (request or {}).get("document") or {}
    rows = [_review_row(v, r) for r in left]
    return {
        "id": (request or {}).get("request_id", ""),
        "document": doc.get("name", ""),
        # why nothing was saved on its own: "Read from a photo: check each value against your paper, then confirm."
        "risky": read_risk.line((request or {}).get("risky")) if rows else "",
        "ok": checked.ok,
        "error_text": "" if checked.ok else UNREADABLE,
        "notes": intake.shown_note(raw.get("notes")) if isinstance(raw, dict) and "__error__" not in raw else "",
        "rows": rows,
        "date_ask": date_question(v, raw, fixes) if rows else None,
        "empty": checked.ok and not rows,
        "empty_text": NOTHING_FOUND if checked.ok and not rows else "",
        "count": max(1, len(rows)),
        "all_label": all_label(sum(r["clean"] for r in rows), len(rows)) if checked.ok else "",
        # Discard asks in place first, as Remove does, and says what it did (D187)
        "discard_ask": f"Discard {changelog.plural(len(rows), 'value')}?",
        "discard_done": f"Discarded {changelog.plural(len(rows), 'value')} from {doc.get('name', '')}.",
    }


def date_question(v, raw, fixes):
    """Asked once for the document: a date like 11/05/2026 is a real day both ways round, so every row held on it (132
    days of the year, for US lab reports) waits on one answer, never a typed date per row (round 35, G-1)."""
    asked = proposal.date_ask(raw, fixes, v.today)
    if asked is None:
        return None
    written, (mdy, dmy), chosen = asked
    said = [units.date_text(d, v.sys) for d in (mdy, dmy)]
    text = f"This document writes dates like {written}. Which is it?"
    # the choice saves nothing: the rows it readies wait for Confirm, and the other way round can still be chosen
    # (round 40, M2: one click saved every row, with no Undo)
    if chosen:
        read = said[0 if chosen == "mdy" else 1]
        text = f"This document writes dates like {written}, read as {read}. Confirm the rows to save them, or choose "
        text += "the other."
    return {
        "text": text,
        "chosen": chosen,
        "choices": [{"order": "mdy", "label": said[0]}, {"order": "dmy", "label": said[1]}],
    }


def all_label(clean, total):
    """Saves every row with no warning of its own, when two or more have none (D173), and says how many: "Confirm all
    6". With rows left that wait for their own look or a Fix it says how many of how many, since it leaves those (D187,
    narrows D174 B3). A row with a warning is confirmed alone (round 63: Confirm all saved round 62's misreads)."""
    if clean < 2:
        return ""
    if clean == total:
        return f"{CONFIRM_ALL} {clean}"
    return f"Confirm {clean} of {total}"


def _same_name(a, b):
    """Case, spaces and punctuation aside: "LDL-C" is "ldl c"."""
    squash = lambda t: "".join(ch for ch in t.lower() if ch.isalnum())  # noqa: E731
    return squash(a) == squash(b)


def review_name(label, m):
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


def _review_row(v, r):
    written_unit = r["unit_as_written"] or ""
    m = dictionary.get(r["metric"])
    name = review_name(r["label"], m)
    # a fasting glucose row says what makes it fasting (D153)
    if r["metric"] in proposal.GLUCOSE:
        name = f"{r['label']} \u00b7 {m['label']} ({glucose_why(r)})"
    return {
        "row": r["row"],
        "name": name,
        "as_written": units.with_unit(r["value_as_written"], written_unit),
        "value_as_written": r["value_as_written"],
        "unit_as_written": written_unit,
        # the Fix boxes start from the last fix, never the misread value it corrected (round 30, H7)
        **fix_boxes(r, written_unit),
        "converted": r["converted"],
        "date": v.date(r["date"]) if r["date"] else (r["date_as_written"] or ""),
        "lab_range": units.range_text(units.lab_range(r["metric"], r["lab_range"])),
        "status": r["status"],
        "status_text": _status_text(r),
        # one click saves it (Confirm, D173): a row to check, or one fixed to ok; a held row
        # (unit unclear, out of bounds, no date) has only Fix
        "savable": r["status"] in SAVABLE,
        # no warning of its own: Confirm all takes it; one with a warning is confirmed, or fixed, alone (round 63)
        "clean": r["status"] == "ok",
        # a change-check row is one click to confirm, or a fix (D169)
        "fixable": r["status"] in ("held", "check"),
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


def recent_docs(env, store, sysname, today, limit=10):
    """The newest documents in the downloads folder (§7 recent-docs). Read only."""
    folder = downloads_folder(env, store)
    # the list's heading names the folder it lists (D187)
    title = "In " + store_mod.shown_path(env, folder)
    wanted = (".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".txt", ".md", ".csv", ".zip")
    found = []
    try:
        names = os.listdir(folder)
    except OSError:
        return {"ok": True, "folder": folder, "title": title, "docs": [], "unlisted": ""}
    unreadable, photos = 0, 0
    for name in names:
        path = os.path.join(folder, name)
        # an iPhone's own photo format: a photo of a lab report is what Add a document asks for (round 33, G-12)
        if name.lower().endswith(HEIC) and os.path.isfile(path):
            photos += 1
            continue
        if not name.lower().endswith(wanted) or not os.path.isfile(path):
            continue
        # a name that isn't UTF-8 can't reach the window and back: it is left out and counted, never the whole list
        # (round 26, review D9)
        if not _text(name):
            unreadable += 1
            continue
        found.append((os.path.getmtime(path), name, path))
    found.sort(reverse=True)
    docs = []
    for mtime, name, path in found[:limit]:
        day = dt.date.fromtimestamp(mtime)
        docs.append({"name": name, "path": path, "modified": units.date_text(day, sysname, today)})
    unlisted = " ".join(t for t in (unlisted_text(unreadable), heic_text(photos)) if t)
    return {"ok": True, "folder": folder, "title": title, "docs": docs, "unlisted": unlisted}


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
