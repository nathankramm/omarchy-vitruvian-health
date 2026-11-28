"""Check-in: readings → one stored value per site, with the §6.5 rules."""

import datetime as dt
import json
import math
import re
import statistics

from . import dictionary, ideal, parse, units
from .clock import day_of, iso
from .store import new_id

DOUBLE_CHECK_SHARE = 0.05
DOUBLE_CHECK_DAYS = 30
TAPE_EVERY_DAYS = 14
FITNESS_EVERY_DAYS = 91
STORED_DIGITS = 4
CHECKIN_SOURCES = ("checkin", "onboarding")


# a unit typed after the number, as people write it on a scale's or a tape's reading: "199.8 lbs" (round 30, G-11)
TYPED_UNIT = re.compile(
    r"^\s*(?P<number>.*?\d)\s*(?P<unit>lbs?|pounds?|kgs?|kilos?|kilograms?|inch(?:es)?|in|\"|cm)\.?\s*$", re.IGNORECASE
)
UNIT_WORDS = {
    "lb": ("lb", "lbs", "pound", "pounds"),
    "kg": ("kg", "kgs", "kilo", "kilos", "kilogram", "kilograms"),
    "in": ("in", "inch", "inches", '"'),
    "cm": ("cm",),
}
UNIT_NAMES = {"lb": "lb", "kg": "kg", "in": "inches", "cm": "cm"}
# a decimal comma no thousands could mean: "199,8" is 199.8 in any locale (round 30, G-11)
ONE_COMMA = re.compile(r"^\d+,\d{1,2}$")


def _unit_of(word):
    return next(unit for unit, words in UNIT_WORDS.items() if word.lower() in words)


def typed_reading(raw, unit, sysname):
    """(value, None) or (None, why) for one typed reading: a unit typed after it is the box's own, or it is asked for
    in the box's unit, never converted unasked; a decimal comma is a decimal."""
    text = raw.strip() if isinstance(raw, str) else raw
    m = TYPED_UNIT.match(text) if isinstance(text, str) else None
    if m:
        said = _unit_of(m.group("unit"))
        if said != units.normalize_unit(unit):
            box = UNIT_NAMES.get(units.normalize_unit(unit), unit)
            return None, f'"{raw}" is in {UNIT_NAMES[said]}, and this box takes {box}: type it in {box}.'
        text = m.group("number").strip()
    if isinstance(text, str) and ONE_COMMA.match(text):
        text = text.replace(",", ".")
    value = parse.measurement(text, sysname)
    return (value, None) if value is not None else (None, f'"{raw}" is not a number.')


def checkin_metrics():
    return [m["id"] for m in dictionary.metrics() if "checkin" in m]


def combine(metric_id, readings):
    """(value, status). Calf keeps the highest of up to three; two readings that
    differ by more than the allowable error (floor 5 mm) ask for a third; three
    store the median; two that agree store their mean."""
    if metric_id == "calf":
        return max(readings[:3]), "ok"
    if len(readings) == 1 or "ansur_allowable_mm" not in dictionary.get(metric_id):
        return readings[0], "ok"
    if len(readings) == 2:
        if abs(readings[0] - readings[1]) > dictionary.allowable_cm(metric_id) + 1e-9:
            return None, "needs_third"
        return (readings[0] + readings[1]) / 2, "ok"
    return statistics.median(readings[:3]), "ok"


def allowable_text(metric_id, sysname):
    """The allowable error as the check-in states it, never more than the rule applies: 1.2 cm is 0.47 in, where "0.5
    in" told two readings half an inch apart they differ by more than it (round 38, A-8)."""
    cm = dictionary.allowable_cm(metric_id)
    if sysname == "us":
        return f"{math.floor(cm / units.CM_PER_IN * 100) / 100:.2f} in"
    return units.length_text(cm, sysname)


def _previous(record, metric_id, day, any_age=False):
    """The latest value of the metric on or before `day`, under 30 days old unless `any_age`. The same day's counts:
    a first weigh-in of 200 lb, then 91 typed in pounds meaning kilograms, saved unasked (round 35, A-7)."""
    prev = None
    for e in record.of(metric_id):
        d = day_of(e["date"])
        if d <= day and (any_age or (day - d).days < DOUBLE_CHECK_DAYS):
            prev = e
    return prev


def _unit_slip(metric_id, res, last):
    """The number typed reads as the last value in another of the metric's units, where in its own it doesn't: 91 typed
    in pounds after 90.7 kg. A data-entry check at any age, never a health claim (round 35, A-7: after 30 days the
    double-check lapsed and a wrong unit was saved unasked)."""
    typed_factor = units.accepted(metric_id, res["unit"])
    if not isinstance(typed_factor, (int, float)) or not last:
        return False
    number = res["value"] / typed_factor
    if abs(res["value"] - last) / last <= DOUBLE_CHECK_SHARE:
        return False
    for factor in dictionary.get(metric_id)["accept_units"].values():
        if isinstance(factor, (int, float)) and factor != typed_factor:
            if abs(number * factor - last) / last <= DOUBLE_CHECK_SHARE:
                return True
    return False


# a weight is held to the last one at any age: after 30 days without a weigh-in, 41 typed for 91 saved unasked and
# drove the bar, the body fat and the plan (round 38, A-7). The waist too, which drives more: 99 typed for 90 cm saved
# unasked 31 days on and moved the body fat from 21% to 28% (round 40, A-4). A data-entry check, never a health claim
ANY_AGE = ("weight", "waist")
# the units a slip is asked between, the window's own spellings
SLIP_UNITS = {"weight": ("lb", "kg")}


def unit_slip_ask(metric_id, res, last):
    """ "Is that 91 lb or 91 kg?" with a choice per unit, the unit typed first, for a number that reads as the last
    value in another unit: "Last reading was 201.2 lb" asked only for Enter, and Enter saved 91 lb (round 38, G-6).
    None when no unit of the pair reads as it."""
    typed = res["raw"][0].strip()
    typed_factor = units.accepted(metric_id, res["unit"])
    number = res["value"] / typed_factor
    others = [
        u
        for u in SLIP_UNITS.get(metric_id, ("in", "cm"))
        if units.accepted(metric_id, u) != typed_factor
        and abs(number * units.accepted(metric_id, u) - last) / last <= DOUBLE_CHECK_SHARE
    ]
    if not others:
        return None
    return _unit_question(res, typed, others)


def _unit_question(res, typed, others):
    """ "Is that 91 lb or 91 kg?": each choice names the readings it answers for, so a box edited after the question is
    never saved under a button that spoke of another number (round 42, B1)."""
    choices = [{"label": f"{typed} {u}", "unit": u, "readings": list(res["raw"])} for u in [res["unit"], *others]]
    return {"status": "ask", "reason": f"Is that {' or '.join(c['label'] for c in choices)}?", "choices": choices}


# a first weight that gives a BMI outside this at the height is most likely the wrong unit: a data-entry check, never a
# health claim (round 29, review #27: "82" saved as 82 lb at 180 cm)
FIRST_WEIGHT_BMI = (15, 60)
WEIGHT_UNITS = ("lb", "kg")


def _plausible(kg, height_cm):
    return FIRST_WEIGHT_BMI[0] <= kg / (height_cm / 100) ** 2 <= FIRST_WEIGHT_BMI[1]


def first_weight_ask(res, record, height_cm):
    """ "Is that 82 lb or 82 kg?" with a choice per unit, the unit typed first, when this is the first weight and its
    BMI is implausible at the height; None otherwise."""
    if height_cm is None or record.current("weight") is not None or _plausible(res["value"], height_cm):
        return None
    typed = res["raw"][0].strip()
    typed_factor = units.accepted("weight", res["unit"])
    number = res["value"] / typed_factor
    others = [
        u
        for u in WEIGHT_UNITS
        if units.accepted("weight", u) != typed_factor and _plausible(number * units.accepted("weight", u), height_cm)
    ]
    return _unit_question(res, typed, others)


def _height_cm(payload_values, record):
    if "height" in payload_values:
        return payload_values["height"]
    e = record.current("height")
    return e["value"] if e else None


def confirmation(site, reading, day):
    """The person's answer to a question about one reading: its site, its readings as typed, its unit and its day."""
    return {"site": site, "reading": reading, "day": day.isoformat() if isinstance(day, dt.date) else day}


def _same_reading(a, b):
    return (
        isinstance(a, dict) and isinstance(b, dict) and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    )


def confirmed_sites(confirm, values, day):
    """The sites whose confirmation is for exactly the reading saved: the same site, readings as typed, unit and day. A
    confirmation belonged to the site, so a reading edited after it, or shown in another unit, was saved as confirmed
    (round 42, B1); a bare site id confirms nothing."""
    out = set()
    for c in confirm if isinstance(confirm, list) else []:
        if not isinstance(c, dict) or not isinstance(c.get("site"), str) or c.get("day") != day.isoformat():
            continue
        if _same_reading(c.get("reading"), values.get(c["site"])):
            out.add(c["site"])
    return out


def evaluate(payload, record, sysname, today):
    """Per metric: {status: ok|needs_third|confirm|refused, value, reason}."""
    day = today
    if payload.get("date"):
        try:
            day = dt.date.fromisoformat(str(payload["date"]))
        except ValueError:
            return None, "date must be YYYY-MM-DD"
        if day > today:
            return None, "date is in the future"
    values = payload.get("values") or {}
    if not isinstance(values, dict) or not values:
        return None, "nothing to save"
    confirm = confirmed_sites(payload.get("confirm"), values, day)
    allowed = checkin_metrics()
    results, combined = {}, {}
    # height first: tape bounds are scaled to it
    order = sorted(values, key=lambda k: (k != "height", k))
    for mid in order:
        spec = values[mid]
        res = _one(mid, spec, allowed, sysname)
        results[mid] = res
        if res["status"] == "ok":
            combined[mid] = res["value"]
    height = _height_cm(combined, record)
    for mid, res in results.items():
        if res["status"] != "ok":
            continue
        reason = _bounds_reason(mid, res["value"], height, sysname)
        top = _waist_over_top(mid, res["value"], height, sysname) if reason else None
        if top and mid not in confirm:
            res.update(status="confirm", reason=top)
            continue
        if reason and not top:
            res.update(status="refused", reason=reason)
            continue
        ask = first_weight_ask(res, record, height) if mid == "weight" and mid not in confirm else None
        if ask:
            res.update(ask)
            continue
        if mid not in confirm:
            res.update(_double_check(mid, res, record, day, sysname, today))
    for mid, res in results.items():
        if "value" in res and res["value"] is not None:
            # the stored value: the check-in must confirm what every surface will show (M-91)
            res["text"] = units.value_text(mid, round(res["value"], STORED_DIGITS), sysname)
    return {"date": day.isoformat(), "results": results}, None


def _double_check(mid, res, record, day, sysname, today):
    """What a reading far from the last one asks, or {}: "Is that 91 lb or 91 kg?" when the number reads as the last
    value in another unit, at any age; else "Last reading was …" past 5% of one under 30 days old, a weight's at any
    age."""
    prev = _previous(record, mid, day, any_age=mid in ANY_AGE)
    last = prev or _previous(record, mid, day, any_age=True)
    slipped = last is not None and last["value"] != 0 and _unit_slip(mid, res, last["value"])
    ask = unit_slip_ask(mid, res, last["value"]) if slipped else None
    if ask:
        return ask
    # a last value of 0 has no ratio, and 0 is a valid fitness score
    if prev is None or prev["value"] == 0:
        return {}
    if abs(res["value"] - prev["value"]) / prev["value"] <= DOUBLE_CHECK_SHARE:
        return {}
    said = units.value_text(mid, prev["value"], sysname)
    return {
        "status": "confirm",
        "reason": f"Last reading was {said} on {units.date_text(day_of(prev['date']), sysname, today)}.",
    }


def _height_boxes(spec, sysname):
    """Height as typed in the feet and inches boxes (or one box): D69."""
    feet = spec.get("feet", spec.get("text", ""))
    inches = spec.get("inches", "")
    got = parse.height(feet, inches, sysname)
    typed = " ".join(str(t) for t in (feet, inches) if str(t).strip())
    if got["status"] != "ok":
        out = {"status": got["status"], "reason": got["reason"]}
        if "choices" in got:
            out["choices"] = got["choices"]
        return out
    # orig keeps the text as typed; its unit is the system's (71 in, or cm)
    unit = "in" if sysname == "us" else "cm"
    return {"status": "ok", "value": got["cm"], "readings": [got["cm"]], "unit": unit, "raw": [typed]}


def _one(mid, spec, allowed, sysname):
    if mid not in allowed:
        return {"status": "refused", "reason": f"{mid} is not entered at a check-in"}
    if not isinstance(spec, dict):
        return {"status": "refused", "reason": "each value needs readings and a unit"}
    if mid == "height" and ("feet" in spec or "text" in spec):
        return _height_boxes(spec, sysname)
    raw = spec.get("readings")
    if raw is None and "value" in spec:
        raw = [spec["value"]]
    if not isinstance(raw, list) or not raw or len(raw) > 3:
        return {"status": "refused", "reason": "each value needs one to three readings"}
    unit = spec.get("unit")
    if units.accepted(mid, unit) is None:
        return {"status": "refused", "reason": f'"{unit}" is not a unit for {dictionary.get(mid)["label"]}.'}
    readings = []
    for r in raw:
        # fractions as a tape is read: 35 3/4, 35¾, 35-3/4 (D69)
        value, reason = typed_reading(r, unit, sysname)
        if value is None:
            return {"status": "refused", "reason": reason}
        readings.append(units.to_canonical(mid, value, unit))
    value, status = combine(mid, readings)
    out = {"status": status, "value": value, "readings": readings, "unit": unit, "raw": [str(r) for r in raw]}
    if status == "needs_third":
        out["reason"] = "The two readings differ by more than " + allowable_text(mid, sysname) + ": take a third."
    return out


def as_typed(mid, spec, sysname):
    """(readings, unit) as a saved entry's `orig` keeps this reading, or None when it isn't one."""
    res = _one(mid, spec, checkin_metrics(), sysname)
    return (res["raw"], res["unit"]) if "raw" in res else None


def _waist_over_top(mid, value, height_cm, sysname):
    """A waist over twice its ideal for the height asks, as a big change does, and is kept when the person says so: a
    real waist there was refused as a slip, and no waist meant no plan (round 37, R24-A6). Then the plan stops with a
    doctor line (lab_stops.waist_stop). None for anything else."""
    if mid != "waist" or height_cm is None:
        return None
    top = units.bounds(mid, ideal.ideal(height_cm)["sites"][mid])[1]
    if value <= top:
        return None
    said = units.value_text(mid, top, sysname)
    return f"Over {said}, twice the ideal waist for your height: check the unit and the reading."


def _bounds_reason(mid, value, height_cm, sysname):
    if mid in dictionary.TAPE_SITES:
        if height_cm is None:
            return "Add your height in Your details first."
        target = ideal.ideal(height_cm)["sites"][mid]
        lo, hi = units.bounds(mid, target)
    else:
        lo, hi = units.bounds(mid)
    if value < lo or value > hi:
        return (
            "Outside "
            + units.value_parts(mid, lo, sysname)[0]
            + "–"
            + units.value_text(mid, hi, sysname)
            + ": check the unit and the reading."
        )
    return None


def entries_for(evaluation, source, now):
    """Index entries for every ok result."""
    out = []
    for mid, res in sorted(evaluation["results"].items()):
        if res["status"] != "ok":
            continue
        unit = res["unit"]
        shown = units.from_canonical(mid, res["value"], unit)
        out.append(
            {
                "id": new_id(),
                "recorded": iso(now),
                "metric": mid,
                "value": round(res["value"], STORED_DIGITS),
                "unit": dictionary.get(mid)["canonical_unit"],
                "date": evaluation["date"],
                "source": source,
                "readings": [round(r, 4) for r in res["readings"]],
                "orig": {"value": f"{units.round_half_up(shown, 2):g}", "unit": unit, "readings": res["raw"]},
                "doc": None,
                "lab_range": None,
                "supersedes": None,
            }
        )
    return out


# ---- what is due ------------------------------------------------------------


def last_tape_day(record):
    """The day of the latest biweekly tape site, any site."""
    days = [record.latest_day(sid) for sid in dictionary.TAPE_SITES if _cadence(sid) == "biweekly"]
    days = [d for d in days if d is not None]
    return max(days) if days else None


def _cadence(mid):
    return dictionary.get(mid)["checkin"]["cadence"]


def due(record, today):
    """{due, last, next}: the check-in is due 14 days after the waist, once a height is set; `last` is the latest
    check-in of any site. The waist drives the estimate and the plan, so its own window sets the date (round 29,
    review #25: a chest measured since reset the date while the waist went months old)."""
    if record.current("height") is None:
        return {"due": False, "last": None, "next": None}
    last = last_tape_day(record)
    waist = record.latest_day("waist")
    if waist is None:
        return {"due": True, "last": last.isoformat() if last else None, "next": today.isoformat()}
    nxt = waist + dt.timedelta(days=TAPE_EVERY_DAYS)
    return {"due": today >= nxt, "last": last.isoformat(), "next": nxt.isoformat()}


def hand_fitness():
    """The fitness tests done by hand at a check-in (VO2 max comes from a watch, an export or a
    document, never typed in the check-in). Always all three; an empty box is not done (D155)."""
    return [m for m in dictionary.ids_in("fitness") if "checkin" in dictionary.get(m)]


def fitness_due(record, today):
    """Due until a test has been done, then every 13 weeks (D74); a next date only once one
    has been done."""
    tests = hand_fitness()
    days = [d for d in (record.latest_day(m) for m in tests) if d is not None]
    if not days:
        return {"due": bool(tests), "last": None, "next": None}
    nxt = max(days) + dt.timedelta(days=FITNESS_EVERY_DAYS)
    return {"due": today >= nxt, "last": max(days).isoformat(), "next": nxt.isoformat()}


def site_plan(record):
    """The metrics a check-in asks for, in order: biweekly always, once-only when
    never measured, the three fitness tests as an optional block (D155)."""
    out = []
    for m in dictionary.metrics():
        cadence = m.get("checkin", {}).get("cadence")
        if cadence is None or m["id"] == "height":
            continue
        if cadence == "once" and record.current(m["id"]) is not None:
            included = False
        else:
            included = cadence != "quarterly"
        out.append({"id": m["id"], "cadence": cadence, "included": included})
    return out
