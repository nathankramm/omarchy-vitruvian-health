"""The one JSON the QML paints (docs/card-contract.md). Read-only: never creates the folder."""

from . import (
    agent,
    body,
    bodyfat,
    checkin,
    checkin_draft,
    details,
    dictionary,
    health_auto_export,
    health_connect,
    ideal,
    lab_stops,
    notes,
    prefs,
    profile,
    reference,
    retest,
    theme,
    units,
    whoop,
)
from .clock import day_of
from .plan_text import numbers as numbers_in
from .record import Record

SCHEMA = 130
NEEDS_DATA = "Needs a weigh-in and a waist measurement"
# the estimate's one line, in Definitions, the export and the README (D174)
ESTIMATE_NOTE = "Estimate, on average about 3 points under a DEXA scan. A DEXA scan is more precise."
SOURCE_WORDS = {"DEXA scan": "DEXA scan", "Measured": "measurement"}
# the hover says how to reach the other layers (D63, D66)
FOOTER = "Click for actions \u00b7 right-click for the menu"
# onboarding's last step: each health export on offer, with its own steps (D146, D180)
# one source for both views (D186); the last step names what each view offers (2026-11-09)
APPLE_STEPS = [
    "On the iPhone: Health → your picture → Export All Health Data → Export.",
    "Send export.zip to this computer. LocalSend works best, since the file stays on your home network (here: "
    "Super + Ctrl + S → Receive). A cloud drive or a USB drive also works; the file is often too large for email.",
]
# every export's last step: its zip onto the window, or the way in its view shows: Choose files… on Add a document, the
# button that opens it on onboarding. No folder is listed (round 79, item 111)
LAST_STEP = {
    "add": "Drop {zip} on this window, or choose it with Choose files… above.",
    "onboarding": "Drop {zip} on this window, or Add the file below.",
}


def exports(view):
    """The exports on offer with their steps, as Add a document ("add") or onboarding shows them."""
    last = LAST_STEP[view]
    rows = [
        {"title": "iPhone: Apple Health export (export.zip)", "steps": [*APPLE_STEPS, last.format(zip="export.zip")]},
        # Health Auto Export's JSON beside it, the quick way from an iPhone (round 77)
        {"title": health_auto_export.TITLE, "steps": [*health_auto_export.STEPS, last.format(zip="the JSON file")]},
    ]
    if health_connect.ENABLED:
        steps = [*health_connect.STEPS, last.format(zip="Health Connect.zip")]
        rows.append({"title": health_connect.TITLE, "steps": steps})
    # WHOOP's own export beside them (round 28, the owner: "we need to include whoop's export steps")
    rows.append({"title": whoop.TITLE, "steps": [*whoop.STEPS, last.format(zip="the zip")]})
    return rows


class View:
    """Everything one card needs, computed once."""

    def __init__(self, store, env, sysname, today, now, read=None):
        self.store = store
        self.env = env
        self.sys = sysname
        self.today = today
        self.now = now
        # `read`: (entries, unread lines) already read from the index, for a view of the record as it stood (round 37)
        entries, self.unread_lines = read if read is not None else store.read_index()
        self.record = Record(entries, today)
        self.body = body.state(self.record, today)

    def mass(self, kg):
        return units.mass_text(kg, self.sys)

    def length(self, cm):
        return units.length_text(cm, self.sys)

    def gap(self, row):
        """A site's gap, in cm, as its shown You and Ideal subtract."""
        return units.shown_gap_cm(row["you_cm"], row["ideal_cm"], self.sys)

    def date(self, day):
        return units.date_text(day, self.sys, self.today)


# ---- body -------------------------------------------------------------------


def _none_at_zero(text):
    """A gap that rounds to zero is none, as the brief says it (M-86)."""
    return text if any(numbers_in(text)) else "none"


def _gap_text(v, kg):
    return _none_at_zero(v.mass(max(kg, 0)))


def _gap_words(v, cm):
    """Which way is good, in words: "3.3 in over", "0.8 in under", never a sign (D187)."""
    way = "over" if cm > 0 else "under"
    return f"{v.length(abs(cm))} {way}"


def average_words(w):
    """ "7-day average", with its count when short of a full week (D103); "" for a single weigh-in."""
    if w["kind"] != "mean7":
        return ""
    return "7-day average" if w["days"] >= 7 else f"7-day average ({w['days']} days)"


def weight_block(v):
    b = v.body
    w = b["weight"]
    if w is None:
        return None
    # a 7-day average says so in the row's name, never alone in a column (D173); the count only
    # when it is short of a full week (D103)
    label = f"Weight, {average_words(w)}" if average_words(w) else "Weight"
    # the row has no date until it is old: then its date is what shows (D185)
    day = day_of(v.record.current("weight")["date"])
    old = retest.is_old(day, v.today, retest.WEIGHT_DAYS)
    return {
        "label": label,
        "you": v.mass(w["kg"]),
        "ideal": v.mass(b["weight_ideal_kg"]),
        # its date, with the word that says what it is (D187)
        "note": "from " + v.date(day) if old else "",
        "old": old,
    }


def body_fat_block(v):
    bf = v.body["body_fat"]
    if bf is None:
        return None
    if bf["kind"] == "measured":
        you = f"{units.num(bf['pct'], 1)}%"
        note = measured_note(v, bf)
    else:
        you = f"{units.num(bf['pct'], 0)}%"
        # "estimate" stays; the error band lives in Definitions, the export and the README (D134, D174)
        note = estimate_note(v, bf)
    ideal_text = f"{units.num(v.body['ideal']['body_fat_pct'], 1)}%"
    return {"label": "Body fat", "you": you, "ideal": ideal_text, "note": note, "kind": bf["kind"]}


DASH = "\u2014"


def tape_rows(v):
    """Every site, always (D73): measured ones over-ideal first, then the rest with
    their ideal at this height and a dash for You, Gap and % of ideal."""
    rows = []
    for r in v.body["tape"]:
        rows.append(
            {
                "id": r["id"],
                "label": dictionary.get(r["id"])["label"],
                "you": v.length(r["you_cm"]),
                "ideal": v.length(r["ideal_cm"]),
                "gap": "at ideal" if r["at_ideal"] else _gap_words(v, v.gap(r)),
                "pct": f"{units.num(r['pct'], 0)}%",
                "measured": True,
            }
        )
    measured = {r["id"] for r in v.body["tape"]}
    for sid in dictionary.TAPE_SITES:
        if sid in measured:
            continue
        rows.append(
            {
                "id": sid,
                "label": dictionary.get(sid)["label"],
                "you": DASH,
                "ideal": v.length(v.body["ideal"]["sites"][sid]),
                "gap": DASH,
                "pct": DASH,
                "measured": False,
            }
        )
    return rows


def tape_status(v):
    """One line under the table: no tape yet, or the last and the next (D73)."""
    due = checkin.due(v.record, v.today)
    text = f"Last check-in {v.date(due['last'])} \u00b7 {due_text(v, due)}" if due["last"] else "No check-in yet"
    return {"text": text, "due": due["due"], "button": "Start check-in"}


def due_text(v, due):
    """ "Due Nov 16", "Due today" on the day, and after it "Overdue since Nov 16", never "Due today" (D187)."""
    if not due["due"]:
        return "Due " + v.date(due["next"])
    if due["next"] < v.today.isoformat():
        return "Overdue since " + v.date(due["next"])
    return "Due today"


# an estimate counts lean mass up to an FFMI of 25 (round 25, D222); when that moved it, it says so (round 29, A5)
CAPPED = "; lean mass counted up to an FFMI of 25"


def estimate_note(v, bf):
    """ "estimate from your waist on May 3": an estimate and everything from it carry the waist's date, so a
    months-old waist never drives the numbers silently (round 29, review #25)."""
    return f"estimate {from_waist(v, bf)}"


def from_waist(v, bf):
    return f"from your waist on {v.date(bf['date'])}"


def measured_note(v, bf):
    """ "DEXA scan, Oct 21": what measured the body fat, and when (D108); "and your weight since" where the weight since
    moved the fat (round 33, M18)."""
    return f"{bf['method']}, {v.date(bf['date'])}" + (", and your weight since" if bf.get("since") else "")


def _estimated_gap(v, kg):
    """A whole number with "about": the tape estimate reads about 3 points under a DEXA scan on average (D108, D174;
    McClung 2025, round 25)."""
    text = _none_at_zero(units.mass_text(max(kg, 0), v.sys, 0))
    return text if text == "none" else "about " + text


# 16 and 17: the ideal is a grown man's, so the gaps are a direction, not a target (round 25)
GROWING_LINE = (
    "Your ideal is set for a fully grown adult body. At 16–17 you're likely still growing, so treat the gaps as "
    "long-term direction, not a target."
)


def age_line(v):
    return GROWING_LINE if details.growing(v.store, v.today) else ""


# a weight under its ideal beside fat to lose reads as a contradiction without it (D187)
FAT_NOT_WEIGHT = "Your weight is under its ideal, so the gap is fat against muscle, not weight."
# an adult's BMI under 18.5 (the WHO's line, as the brief's hold reads it): Body showed fat to lose and nothing said the
# weight itself was low (round 38, A-4)
LOW_BMI_NOTE = "Your BMI is under 18.5, which is underweight: talk to your doctor before you try to lose fat."


def low_bmi(v):
    """An adult whose BMI is under 18.5; at 16 and 17 an adult's BMI line doesn't apply."""
    from . import brief  # brief imports this module

    b = v.body
    if b["weight"] is None or b["height_cm"] is None or details.growing(v.store, v.today):
        return False
    return b["weight"]["kg"] / (b["height_cm"] / 100) ** 2 < brief.LEAN_BMI_BELOW


def headline_note(v, head):
    """One line under the headlines: a BMI under 18.5, or a weight under its ideal with fat to lose; else ""."""
    b = v.body
    if low_bmi(v):
        return LOW_BMI_NOTE
    fat = next((h for h in head if h["id"] == "fat"), None)
    if fat is None or fat["value"] == "none" or b["weight"] is None:
        return ""
    if b["weight"]["kg"] >= b["weight_ideal_kg"]:
        return ""
    return FAT_NOT_WEIGHT


def headline(v):
    """Fat to lose and muscle to build, measured or estimated (D108)."""
    g, bf = v.body["gaps"], v.body["body_fat"]
    if g is None:
        return []
    measured = bf["kind"] == "measured"
    shown = (lambda kg: _gap_text(v, kg)) if measured else (lambda kg: _estimated_gap(v, kg))
    return [
        {"id": "fat", "label": "Fat to lose", "value": shown(g["fat_to_lose_kg"])},
        {"id": "lean", "label": "Muscle to build", "value": shown(g["lean_to_gain_kg"])},
    ]


def body_view_fat(v):
    """The Body table's body-fat row; its source is said once, under the headlines (D111)."""
    bf = body_fat_block(v)
    if bf is not None and v.body["gaps"] is not None:
        bf["note"] = ""
    return bf


def headline_source(v):
    """Both gaps come from one body-fat value: say its source once, under both (D111)."""
    bf = v.body["body_fat"]
    if v.body["gaps"] is None:
        return ""
    if bf["kind"] == "measured":
        since = " and your weight since" if bf.get("since") else ""
        return f"both from your {v.date(bf['date'])} {SOURCE_WORDS[bf['method']]}{since}"
    # a scan past its days: the numbers moved overnight, so say why (D187)
    lapsed = bodyfat.latest_measured(v.record)
    if lapsed is not None:
        scan = f"{v.date(lapsed['date'])} {SOURCE_WORDS[bodyfat.method(lapsed)]}"
        return f"both estimated {from_waist(v, bf)} and your weight; your {scan} is over {bodyfat.FRESH_DAYS} days old"
    return f"both estimated {from_waist(v, bf)} and your weight" + (CAPPED if bf.get("capped") else "")


def definition_parts(v):
    """The footer line in three parts; the height in the middle opens Your details (D163)."""
    idl = v.body["ideal"]
    a = ideal.anchor(idl["sex"])
    return {
        "before": "The ideal at ",
        "height": units.height_text(v.body["height_cm"], v.sys),
        "after": f": {units.num(a['body_fat_pct'], 1)}% body fat, "
        f"FFMI {units.num(idl['ffmi'], 1)} ({a['ffmi_at_ref']:g} × height ÷ {a['ref_height_m']:.2f} m), "
        f"waist {v.length(idl['sites']['waist'])} ({dictionary.ideal_ratio('waist', idl['sex']):g} × height).",
    }


def body_view(v):
    b = v.body
    if b["height_cm"] is None:
        return None
    head = headline(v)
    return {
        "height": units.height_text(b["height_cm"], v.sys),
        "headline": head,
        "headline_note": headline_note(v, head),
        "age_line": age_line(v),
        "headline_source": headline_source(v),
        "needs": "" if b["gaps"] is not None else NEEDS_DATA,
        "weight": weight_block(v),
        "body_fat": body_view_fat(v),
        "tape": tape_rows(v),
        "tape_status": tape_status(v),
        "definition_parts": definition_parts(v),
        "ffmi_note": "At this height the ideal's FFMI is above 25." if ideal.ffmi_above_line(b["height_cm"]) else "",
        "notes": [],
    }


# ---- check-in -----------------------------------------------------------------


def _entry_unit(mid, sysname):
    m = dictionary.get(mid)
    if m["canonical_unit"] == "cm":
        return units.length_unit(sysname)
    if m["canonical_unit"] == "kg":
        return units.mass_unit(sysname)
    return m["display"][sysname]["unit"]


def _site(v, mid, included):
    m = dictionary.get(mid)
    last = v.record.current(mid)
    idl = v.body["ideal"]
    target = ""
    if idl is not None:
        if mid in idl["sites"]:
            target = v.length(idl["sites"][mid])
        elif mid == "weight":
            target = v.mass(v.body["weight_ideal_kg"])
        elif mid in idl["fitness"]:
            target = units.value_text(mid, idl["fitness"][mid], v.sys)
    allow = ""
    if "ansur_allowable_mm" in m and mid != "calf":
        allow = checkin.allowable_text(mid, v.sys)
    return {
        "id": mid,
        "label": m["label"],
        "unit": _entry_unit(mid, v.sys),
        "instruction": m["checkin"]["instruction"],
        # the line where the tape sites start (round 63); "" on every other site
        "lead": "",
        "readings": m["checkin"]["readings"],
        "cadence": m["checkin"]["cadence"],
        "included": included,
        "last": (units.value_text(mid, last["value"], v.sys) + " · " + v.date(last["date"])) if last else "",
        # a check-in's reading of today's already: a second check-in the same day starts past it, and marks it done
        # (round 40, G-6: it opened on Weight with nothing marked); a weigh-in from the bar asks nothing of it
        "saved_today": last is not None and last.get("source") == "checkin" and day_of(last["date"]) == v.today,
        "ideal": target,
        "allowable": allow,
        "boxes": box_labels(mid),
        "third_label": "Reading 3",
    }


def box_labels(mid):
    """The label above each entry box (D75): 'Reading 2 (optional)' except where three
    readings are always taken (calf)."""
    n = dictionary.get(mid)["checkin"]["readings"]
    if n == 1:
        return ["Reading"]
    if n >= 3:
        return [f"Reading {i}" for i in range(1, n + 1)]
    return ["Reading 1", "Reading 2 (optional)"]


# where the tape sites start: one side, the same tape (round 63: the check-in never said which side to measure)
SIDE = "Measure your right side, with the same tape each time."


def _side_first(sites):
    """The SIDE line on the first tape site the check-in asks for (the waist, always asked)."""
    first = next((s for s in sites if s["id"] in dictionary.TAPE_SITES and s["included"]), None)
    return [{**s, "lead": SIDE if s is first else ""} for s in sites]


def checkin_view(v):
    sites = _side_first([_site(v, s["id"], s["included"]) for s in checkin.site_plan(v.record)])
    return {
        "fitness_due": checkin.fitness_due(v.record, v.today)["due"],
        "height": _site(v, "height", v.record.current("height") is None),
        "sites": sites,
    }


# ---- bar and quick view -------------------------------------------------------


def bar(v, extra):
    """The bar is the figure alone (D59) and shows only the index (D119): `attention` paints it
    yellow for a value to check or a check-in due, `spinning` pulses it while anything runs: an import, an Add, a plan
    (round 26). With it, the status line."""
    if v.body["height_cm"] is None:
        return {"attention": False, "spinning": False}, ""
    attention = bool(extra.get("held_count")) or checkin.due(v.record, v.today)["due"] or bool(stops(v))
    return {"attention": attention, "spinning": not attention and bool(extra.get("running"))}, lead_line(v)


def stops(v):
    """The stop lines, the blood pressure's then a symptom's: the most urgent sentence there is paints the bar and leads
    the hover, so closing the window never hides it (round 30, M9)."""
    bp = notes.bp_stop(v.record, v.today, v.sys)
    symptom = profile.symptom_stop(profile.load(v.store))
    return [t for t in (bp, symptom, lab_stops.stop(v)) if t]


def lead_line(v):
    """The status line is the waist against its ideal, always (D107, D119)."""
    waist = next((r for r in v.body["tape"] if r["id"] == "waist"), None)
    if waist is None:
        return "Measure your waist to start"
    if waist["at_ideal"]:
        return "Waist: at your ideal"
    # under it is no distance to go (round 28, review A8)
    side = "under your ideal" if waist["gap_cm"] < 0 else "to your ideal"
    return f"Waist: {v.length(abs(v.gap(waist)))} {side}"


def quick(v, status="", importing=False):
    """The hover (D139): the waist line, then always Weight, Waist and Body fat (its source line:
    what measured it, or "estimate"), a dash where nothing is known yet; then the check-in and what
    waits for review, the footer. No ranked or changing site rows: the full table lives on Body.
    Nothing about a plan or a phase."""
    b = v.body
    if b["height_cm"] is None:
        return {
            "status": status,
            "header": None,
            "rows": [],
            "lines": [{"text": "Enter your height to see your ideal.", "attention": False}],
            "footer": FOOTER,
        }
    w = weight_block(v)
    waist = next((r for r in b["tape"] if r["id"] == "waist"), None)
    bf = body_fat_block(v)
    rows = [
        {
            "label": "Weight",
            "you": w["you"] if w else DASH,
            "ideal": v.mass(b["weight_ideal_kg"]),
            # the number is the 7-day average, as Body's row says (round 65, D517)
            "note": average_words(b["weight"]) if b["weight"] else "",
        },
        {
            "label": dictionary.get("waist")["label"],
            "you": v.length(waist["you_cm"]) if waist else DASH,
            "ideal": v.length(b["ideal"]["sites"]["waist"]),
            "note": "",
        },
        {
            "label": "Body fat",
            "you": bf["you"] if bf else DASH,
            "ideal": f"{units.num(b['ideal']['body_fat_pct'], 1)}%",
            "note": bf["note"] if bf else "",
        },
    ]
    due = checkin.due(v.record, v.today)
    lines = [{"text": t, "attention": True} for t in stops(v)]
    if due["due"]:
        when = due_text(v, due)
        lines.append({"text": "Check-in " + when[:1].lower() + when[1:], "attention": True})
    elif due["next"]:
        lines.append({"text": "Check-in due " + v.date(due["next"]), "attention": False})
    if importing:
        lines.append({"text": "Importing\u2026", "attention": False})
    # the card's column is narrow: a date never breaks from its day, or from the word that leads it in (D517)
    for row in rows:
        row["note"] = units.date_kept(row["note"])
    for line in lines:
        line["text"] = units.date_kept(line["text"])
    return {
        "status": status,
        "header": {"you": "You", "ideal": "Ideal at " + units.height_text(b["height_cm"], v.sys)},
        "rows": rows,
        "lines": lines,
        "footer": FOOTER,
    }


def onboarding(v):
    return {
        "has_height": v.body["height_cm"] is not None,
        "has_checkin": checkin.last_tape_day(v.record) is not None,
        # D163: the birth year comes right after the height, required, year only
        "has_birth_year": details.birth_year(v.store) is not None,
        "birth_year_title": "Your birth year",
        # the agent is introduced on its own step, so the year step doesn't name it first (D187)
        "birth_year_intro": "Year only. Plans use your age; no ideal does.",
        "birth_year_button": "Next",
        # what a dim Next waits for (D187)
        "birth_year_waits": f"Next waits for a year from {details.FIRST_BIRTH_YEAR} to {v.today.year}.",
        "agent_set": bool(agent.default_agent(v.env)),
        "exports": exports("onboarding"),
        # Add a document's steps: the same source, its last step naming Choose files… above (D190, round 79)
        "add_exports": exports("add"),
        "height_intro": height_intro(v),
        # a metric person on an en_US locale gets US units (review #27): onboarding says which, and where to change it
        "units_line": UNITS_LINE[v.sys],
        "height_button": "Next",
        "age_line": age_line(v),
    }


UNITS_LINE = {
    "us": "Units: US (feet, inches, pounds). To use metric, change Units in the bar widget's settings.",
    "metric": "Units: metric (centimeters, kilograms). To use US units, change Units in the bar widget's settings.",
}


def height_intro(v):
    """The onboarding's first line (D97), the reference height in the user's units first."""
    ref_cm = ideal.anchor()["ref_height_m"] * 100
    metric = f"{ref_cm / 100:.2f} m"
    us = units.feet_inches(units.round_half_up(ref_cm / units.CM_PER_IN, 0))  # whole inches: 5′11″
    at = f"{us} ({metric})" if v.sys == "us" else f"{metric} ({us})"
    return f"Enter your height. Vitruvian's ideal is one male build, defined at {at} and scaled to your height."


# held by the window's width or its height (round 38, F-3)
ZOOM_HELD = "Zoom held at {held} on this tab: make the window larger to see {saved}."
# below the smallest step a person sets, the steps only a narrow window holds: under 504 px Body's % column and
# Review's Fix and Confirm ran past the edge at 80% (round 40, F-6); never saved, never a Ctrl − step
FIT_ONLY_ZOOMS = (60, 70)


def zoom_steps():
    fit = [{"zoom": z / 100, "percent": z, "text": f"{z}%", "fit_only": True} for z in FIT_ONLY_ZOOMS]
    return fit + [{"zoom": z / 100, "percent": z, "text": f"{z}%", "fit_only": False} for z in prefs.ZOOMS]


# ---- the card -----------------------------------------------------------------


def build(store, env, sysname, today, now, extra):
    """`extra` carries what later phases add (what waits, import, plan, health, records)."""
    v = View(store, env, sysname, today, now)
    start = "body"
    if v.body["height_cm"] is None:
        start = "onboarding"
    elif extra.get("held_count"):
        # the values that wait are on their document's line (round 64)
        start = "records"
    face, status = bar(v, extra)
    card = {
        "schema": SCHEMA,
        # the window's zoom, Ctrl + and Ctrl − (round 32); the bar and the hover card keep their size
        "zoom": prefs.zoom_percent(store) / 100,
        # its steps, each as the window names it, and the line for a zoom a narrow window holds lower (round 35, M16)
        "zoom_steps": zoom_steps(),
        "zoom_held": ZOOM_HELD,
        "units": sysname,
        "folder": store.path,
        "exists": store.exists(),
        "sample": store.has("SAMPLE"),
        "start_view": start,
        "theme": theme.palette(env),
        "bar": face,
        "quick": quick(v, status, bool(extra.get("importing"))),
        "body": body_view(v),
        "checkin": checkin_view(v),
        "onboarding": onboarding(v),
        "numbers": numbers(v),
        # Definitions (D135), read-only, from the dictionary and data/sources.json
        "reference": reference.view(v),
        # Your details (D163): height and birth year, from the right-click menu or Body's height
        "details": details.form(v),
    }
    # the check-in outside the window (round 36, H1): its draft on disk, and what leaving it saved
    card["checkin_draft"], card["window_notice"] = checkin_draft.for_card(store, v.today, v.sys)
    return card, v


def numbers(v):
    """Raw values for the oracle (tests/oracle_vitruvian.py); the QML never reads them."""
    b = v.body
    if b["height_cm"] is None:
        return {"height_cm": None}
    idl = b["ideal"]
    out = {
        "height_cm": b["height_cm"],
        "ideal": {k: idl[k] for k in ("weight_kg", "lean_kg", "fat_kg", "ffmi", "bmi")},
        "ideal_sites": dict(idl["sites"]),
        "weight_ideal_kg": b["weight_ideal_kg"],
        "weight_kg": b["weight"]["kg"] if b["weight"] else None,
        "weight_kind": b["weight"]["kind"] if b["weight"] else None,
        "body_fat_pct": b["body_fat"]["pct"] if b["body_fat"] else None,
        "body_fat_kind": b["body_fat"]["kind"] if b["body_fat"] else None,
        "phase": b["phase"],
        "tape_gap_cm": {r["id"]: r["gap_cm"] for r in b["tape"]},
        "tape_order": [r["id"] for r in b["tape"]],
        "tape_at_ideal": sorted(r["id"] for r in b["tape"] if r["at_ideal"]),
    }
    if b["gaps"]:
        out.update({k: b["gaps"][k] for k in ("fat_kg", "lean_kg", "fat_to_lose_kg", "lean_to_gain_kg")})
    return out
