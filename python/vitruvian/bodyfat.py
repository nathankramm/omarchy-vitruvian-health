"""Body fat used for the gaps: measured if fresh, else the Army one-site estimate (§6.2)."""

import datetime as dt

from . import dictionary, retest, trends, units
from .clock import day_of
from .units import CM_PER_IN, KG_PER_LB

FRESH_DAYS = 28
# a health export's body fat came from a scale: kept in Records, never used (D141, D144)
SCALE_SOURCES = ("apple_health", "health_connect")
# Army Directive 2023-11 one-site equation, fielded coefficients (D6)
ARMY_CONSTANT = -26.97
ARMY_WEIGHT_LB = 0.12
ARMY_WAIST_IN = 1.99


def army_one_site(weight_kg, waist_cm):
    return ARMY_CONSTANT - ARMY_WEIGHT_LB * (weight_kg / KG_PER_LB) + ARMY_WAIST_IN * (waist_cm / CM_PER_IN)


def method(entry):
    """What measured it, in the user's words (D108): a DEXA scan when the document says so,
    otherwise just "Measured"."""
    doc = entry.get("doc") or {}
    orig = entry.get("orig") or {}
    words = f"{doc.get('name') or ''} {orig.get('label') or ''}".lower()
    if "dexa" in words or "dxa" in words:
        return "DEXA scan"
    return "Measured"


def measured_rows(record, metric="body_fat_pct"):
    """Body fat or lean mass from a scan report or a hand entry; never a scale's (D144)."""
    return [e for e in record.of(metric) if e.get("source") not in SCALE_SOURCES]


def latest_measured(record, metric="body_fat_pct"):
    rows = measured_rows(record, metric)
    return rows[-1] if rows else None


def tape_weight(record, waist_day):
    """The weight that goes with a waist: the 7-day average ending on its day with 3 or more days (D11's window, round
    25), else the weigh-in nearest its day within that week either side, the earlier on a tie; None when none is that
    near. A 2024 weigh-in set the lean mass of a November waist when the next day's was there (round 33, H5)."""
    days = trends.daily_weights(record)
    window = [kg for d, kg in days.items() if d <= waist_day and (waist_day - d).days < trends.WINDOW_DAYS]
    if len(window) >= trends.MIN_DAYS:
        return sum(window) / len(window)
    near = [(abs((d - waist_day).days), d > waist_day, kg) for d, kg in days.items()]
    near = [n for n in near if n[0] < trends.WINDOW_DAYS]
    return min(near)[2] if near else None


def paired_pct(weight_kg, waist_cm, tape_kg):
    """The estimate as of today: the Army equation on the waist and its own week's weight sets lean mass, and the
    weight since then moves only the fat (round 25, review #9); with no weigh-in that near, today's weight alone."""
    if tape_kg is None:
        return army_one_site(weight_kg, waist_cm)
    lean = tape_kg * (1 - army_one_site(tape_kg, waist_cm) / 100)
    return 100 * (weight_kg - lean) / weight_kg


# an estimate never counts more lean mass than a fat-free mass index of 25 at 1.80 m, which men rarely pass without
# drugs (Kouri 1995, normalized as FFM/h² + 6.3 × (1.80 − h)); a scan measures it and is never capped (round 25)
FFMI_CAP = 25.0
FFMI_REF_M = 1.80
FFMI_PER_M = 6.3


def lean_cap_kg(height_cm):
    h = height_cm / 100.0
    return (FFMI_CAP - FFMI_PER_M * (FFMI_REF_M - h)) * h**2


def capped(pct, weight_kg, height):
    """The estimate with its lean mass held under the cap: the rest of the weight is fat."""
    if height is None:
        return pct
    cap = lean_cap_kg(height["value"])
    lean = weight_kg * (1 - pct / 100)
    return pct if lean <= cap else 100 * (weight_kg - cap) / weight_kg


def scan_pct(record, today, measured):
    """A scan's body fat as of today: its own week's weight sets lean mass, and the weight since moves only the fat
    (round 33, M18: 4 kg lost after a DEXA read as lean mass lost); with no weigh-in that near, the scan's figure. A
    move that leaves the metric's bounds came from a weigh-in that can't be his (round 35, A-9: someone else's 60 kg on
    a shared scale read "-6.7%" as measured), so the scan's own figure stands."""
    scan_kg = tape_weight(record, day_of(measured["date"]))
    weight = trends.weight_shown(record, today)
    if scan_kg is None or weight is None:
        return measured["value"]
    lean = scan_kg * (1 - measured["value"] / 100)
    moved = 100 * (weight["kg"] - lean) / weight["kg"]
    low, high = dictionary.get("body_fat_pct")["bounds"]
    return moved if low <= moved <= high else measured["value"]


def _weight_while_current(record, today, waist_day, kg_today):
    """The weight that moves the estimate's fat: today's while the waist is current, else the weight shown on the last
    day it was, the waist's own limit (D185). Lean mass held since a waist months old turned every kilogram into fat:
    110 kg and a 110 cm waist, then 80 kg 400 days on, read "4%" and "Fat to lose none" (round 35, A-11; R27-#25)."""
    limit = waist_day + dt.timedelta(days=retest.TAPE_DAYS)
    if today <= limit:
        return kg_today
    days = {d: kg for d, kg in trends.daily_weights(record).items() if d <= limit}
    if not days:
        return kg_today
    window = [kg for d, kg in days.items() if (limit - d).days < trends.WINDOW_DAYS]
    return sum(window) / len(window) if len(window) >= trends.MIN_DAYS else days[max(days)]


def body_fat(record, today):
    """{pct, kind: measured|estimate, date, source, method} or None."""
    measured = latest_measured(record)
    if measured is not None and (today - day_of(measured["date"])).days <= FRESH_DAYS:
        pct = scan_pct(record, today, measured)
        return {
            "pct": pct,
            # the weight since the scan moved the fat: said beside the scan (round 33, M18), only where the figure
            # shown moved (round 35, A-10: a round trip's last bit said "and your weight since" of the scan day's own)
            "since": units.num(pct, 1) != units.num(measured["value"], 1),
            "kind": "measured",
            "date": str(measured["date"])[:10],
            "source": measured.get("source"),
            "method": method(measured),
        }
    weight = trends.weight_shown(record, today)
    waist = record.current("waist")
    if weight is None or waist is None:
        return None
    waist_day = day_of(waist["date"])
    kg = _weight_while_current(record, today, waist_day, weight["kg"])
    pct = paired_pct(kg, waist["value"], tape_weight(record, waist_day))
    # under the metric's own bound the equation has left the people it was fit to (M-88); over the top one, after the
    # lean cap, it has too (round 33, A-10: 300 kg and a 160 cm waist read 73% and a cut of 206 kg)
    low, high = dictionary.get("body_fat_pct")["bounds"]
    if pct < low:
        return None
    held = capped(pct, kg, record.current("height"))
    if held > high:
        return None
    return {
        "pct": held,
        # the cap moved it: said beside the estimate, so 9% read as 20% is never unexplained (round 29, review A5)
        "capped": held != pct,
        "kind": "estimate",
        "date": str(waist["date"])[:10],
        "source": "estimate",
        "method": "estimate",
    }
