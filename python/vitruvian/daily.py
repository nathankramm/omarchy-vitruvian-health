"""The daily ideals (D164): each daily metric judged on its 30-day mean, never one day, from the
rule in data/dictionary.json (`daily_ideal`) and the evidence in data/sources.json. HRV has no
ideal: it is compared with its own 30-day mean from the same source and device."""

from . import device_words, dictionary, units
from .clock import day_of, time_order

MEAN_DAYS = 30
OWN_TREND = "Your own trend"
TREND_IDEAL = "No fixed ideal: your latest against your own 30-day average from the same device."
DOCTOR = "Your 30-day average resting heart rate is 30 bpm or less. Consider checking with your doctor."
LONG_SLEEP = "Your sleep averages 9 h or more, outside the 7–9 h ideal. Don't cut sleep to reach it."
TREND_WORDS = {1: "latest above your average", 0: "latest at your average", -1: "latest below your average"}
# blood pressure is every reading (D37); anything else is one value a day
EVERY_READING = ("bp_systolic", "bp_diastolic")


def rule(mid):
    return (dictionary.get(mid) or {}).get("daily_ideal")


def _in_window(entry, today):
    return 0 <= (today - day_of(entry["date"])).days < MEAN_DAYS


def origin(entry):
    """Where a reading came from: its source and, for an import, its device by fingerprint (device_words)."""
    device = entry.get("source_name")
    if device is None and entry.get("key"):
        device = str(entry["key"]).rsplit("|", 1)[-1]
    return (entry.get("source"), device_words.identity(device))


def one_a_day(rows):
    """Each day once: rows come in the record's order, so the last of a day is its winner (§5.3)."""
    return list({day_of(e["date"]): e for e in rows}.values())


def once_an_instant(rows):
    """Each instant once, its higher value: a cuff that syncs to Apple Health and Health Connect put each reading in
    the record twice, and two readings counted as the four the 14-day line needs (round 38, A-6). A reading dated with
    no time (a document's) names no instant, so it is its own."""
    kept = {}
    for e in rows:
        stamp = str(e["date"])
        at = time_order(stamp) if len(stamp) > 10 else e["id"]
        if at not in kept or e["value"] > kept[at]["value"]:
            kept[at] = e
    return list(kept.values())


def readings_30(record, mid, today):
    """The readings a 30-day mean rests on, each day once (blood pressure aside), so two sources on
    one day don't average into a value neither read; for an own-trend metric (HRV) only the latest
    reading's source and device, which comes first or another device could win its days."""
    rows = [e for e in record.of(mid) if _in_window(e, today)]
    r = rule(mid)
    if r and r["direction"] == "own_trend" and rows:
        latest = record.current(mid)
        rows = [e for e in rows if origin(e) == origin(latest)]
    return once_an_instant(rows) if mid in EVERY_READING else one_a_day(rows)


def mean_30(record, mid, today):
    vals = [e["value"] for e in readings_30(record, mid, today)]
    return sum(vals) / len(vals) if vals else None


def shown(mid, value):
    """The value as the table shows it, whole units (bpm, mmHg, steps, ms, minutes of sleep): the
    ideal is judged on what the user sees, so "60 bpm" is never outside "≤ 60 bpm"."""
    return units.round_half_up(value, 0)


def met(mid, mean):
    """True or False against the ideal; None without a mean or without an ideal (HRV)."""
    r = rule(mid)
    if mean is None or r is None or r["direction"] == "own_trend":
        return None
    v = shown(mid, mean)
    d = r["direction"]
    if d == "at_most":
        return v <= r["value"]
    if d == "below":
        return v < r["value"]
    if d == "at_least":
        return v >= r["value"]
    return r["low"] <= v < r["high"]


def soft_flag(mid, mean):
    """Sleep at 9 h or more on average: a neutral flag, never a target (D164)."""
    r = rule(mid)
    if mean is None or r is None or "soft_at_or_above" not in r:
        return ""
    return LONG_SLEEP if shown(mid, mean) >= r["soft_at_or_above"] else ""


def doctor(mid, mean):
    """Resting heart rate at or below 30 bpm on average: a doctor line, not a stop flag."""
    r = rule(mid)
    if mean is None or r is None or "doctor_at_or_below" not in r:
        return ""
    return DOCTOR if shown(mid, mean) <= r["doctor_at_or_below"] else ""


def trend(record, mid, today):
    """For HRV: the latest reading against its same-source 30-day mean, at the shown precision."""
    latest = record.current(mid)
    mean = mean_30(record, mid, today)
    if latest is None or mean is None:
        return ""
    a, b = shown(mid, latest["value"]), shown(mid, mean)
    return TREND_WORDS[(a > b) - (a < b)]


def ideal_text(mid):
    """ "≤ 60 bpm", "< 120 mmHg", "7–9 h", "≥ 8,000", "Your own trend"."""
    r = rule(mid)
    d = r["direction"]
    if d == "own_trend":
        return OWN_TREND
    if d == "range":
        return f"{units.num(r['low'] / 60)}–{units.num(r['high'] / 60)} h"
    sign = {"at_most": "≤", "below": "<", "at_least": "≥"}[d]
    unit = r.get("unit_text", "")
    return f"{sign} {units.num(r['value'])}{' ' + unit if unit else ''}"


def bp_ideal_text():
    """The blood-pressure row's one ideal: "< 120/80 mmHg"."""
    return f"< {units.num(rule('bp_systolic')['value'])}/{units.num(rule('bp_diastolic')['value'])} mmHg"


def judged(record, mid, today):
    """Everything about one metric's ideal, for Health, Definitions and the brief."""
    mean = mean_30(record, mid, today)
    r = rule(mid)
    out = {
        "ideal": ideal_text(mid),
        "direction": r["direction"],
        "mean": mean,
        "met": met(mid, mean),
        "soft_flag": soft_flag(mid, mean),
        "doctor": doctor(mid, mean),
        "trend": trend(record, mid, today) if r["direction"] == "own_trend" else "",
    }
    return out
