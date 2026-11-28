"""The oracle: §6 re-implemented from the blueprint's text, importing nothing from
the engine. tests/test_oracle.py runs the engine on every scenario and compares;
tools/mutants.py proves a one-defect engine fails it."""

import datetime as dt
import json
import math
import os

LB = 0.45359237
INCH = 2.54

# §6.1, typed from the blueprint's table
RATIO = {
    "waist": 0.445,
    "neck": 0.217111,
    "shoulders": 0.660701,
    "chest": 0.563504,
    "hips": 0.550426,
    "biceps_flexed": 0.202763,
    "forearm_flexed": 0.176330,
    "wrist": 0.099145,
    "thigh_upper": 0.340758,
    "thigh_above_knee": 0.226411,
    "calf": 0.219480,
    "ankle": 0.130153,
    "arm_span": 1.039614,
}
# §6.5 allowable error, mm
ALLOW_MM = {
    "waist": 12,
    "chest": 14,
    "shoulders": 12,
    "hips": 12,
    "biceps_flexed": 6,
    "forearm_flexed": 5,
    "wrist": 3,
    "thigh_upper": 6,
    "thigh_above_knee": 4,
    "calf": 4,
    "ankle": 4,
    "neck": 6,
    "arm_span": 10,
    "height": 6,
}
RANK = {"checkin": 3, "quick": 3, "onboarding": 3, "details": 3, "document": 2, "apple_health": 1, "health_connect": 1}


def ideal(height_cm):
    s = height_cm / 180.0
    lean = 71.28 * s * s * s
    weight = lean / 0.865
    return {
        "lean_kg": lean,
        "weight_kg": weight,
        "fat_kg": lean * 0.135 / 0.865,
        "ffmi": 22 * s,
        "bmi": weight / (height_cm / 100.0) ** 2,
        "sites": {k: r * height_cm for k, r in RATIO.items()},
    }


def csv_row(height_in):
    """The perfect-man-by-height.csv columns for a whole inch, rounded to 0.1."""
    i = ideal(height_in * INCH)
    row = {
        "weight_lb": i["weight_kg"] / LB,
        "lean_lb": i["lean_kg"] / LB,
        "body_fat_pct": 13.5,
        "ffmi": i["ffmi"],
        "bmi": i["bmi"],
    }
    for k in RATIO:
        row[k + "_in"] = i["sites"][k] / INCH
    return {k: round(v, 1) for k, v in row.items()}


# ---- the record ------------------------------------------------------------------


def day(s):
    return dt.date.fromisoformat(str(s)[:10])


def load(home):
    path = os.path.join(home, "index.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def effective(entries, today):
    # a void entry withdraws its target and the target's own supersede (D167); a later void can
    # withdraw an earlier one (Restore, D173), so read the voids from the end of the file
    withdrawn = set()
    for e in entries[::-1]:
        if e.get("void") and e.get("supersedes") and e["id"] not in withdrawn:
            withdrawn.add(e["supersedes"])
    # a value still standing also replaces, through every withdrawn value beneath it, what that one replaced
    # (round 38, B-5: Remove of a middle run must not bring back the first under the newest)
    target = {e["id"]: e.get("supersedes") for e in entries}
    gone = set(withdrawn)
    for e in entries:
        if not e.get("supersedes") or e["id"] in withdrawn:
            continue
        under = e["supersedes"]
        gone.add(under)
        steps = 0
        while not e.get("void") and under in withdrawn and target.get(under) and steps < len(entries):
            under = target[under]
            gone.add(under)
            steps += 1
    keep = []
    for e in entries:
        if e["id"] in gone or e.get("void"):
            continue
        if day(e["date"]) > today:
            continue
        keep.append(e)
    return keep


def winners(entries, metric):
    """{day: winning entry}: a hand entry beats a document beats Apple Health."""
    best = {}
    for e in entries:
        if e.get("metric") != metric:
            continue
        d = day(e["date"])
        key = (RANK.get(e["source"], 0), str(e["date"]), str(e.get("recorded", "")), e["id"])
        if d not in best or key > best[d][0]:
            best[d] = (key, e)
    return {d: v[1] for d, v in best.items()}


def current(entries, metric):
    w = winners(entries, metric)
    return w[max(w)] if w else None


def weight_shown(entries, today):
    w = winners(entries, "weight")
    if not w:
        return None, None
    recent = [e["value"] for d, e in w.items() if today - dt.timedelta(days=6) <= d <= today]
    if len(recent) >= 3:
        return sum(recent) / len(recent), "mean7"
    return w[max(w)]["value"], "latest"


def _paired_weight(entries, wd):
    """The weight that goes with a tape or a scan on day `wd`: the 7-day average ending that day with 3 or more days,
    else the nearest weigh-in within 6 days either side, the earlier on a tie, else None."""
    ws = winners(entries, "weight")
    week = [e["value"] for d, e in ws.items() if wd - dt.timedelta(days=6) <= d <= wd]
    near = sorted((abs((d - wd).days), d > wd, e["value"]) for d, e in ws.items() if abs((d - wd).days) <= 6)
    return sum(week) / len(week) if len(week) >= 3 else (near[0][2] if near else None)


def body_fat(entries, today):
    # a scale's body fat (either export) is never used (D144)
    m = current([e for e in entries if e["source"] not in ("apple_health", "health_connect")], "body_fat_pct")
    w, _ = weight_shown(entries, today)
    if m and (today - day(m["date"])).days <= 28:
        # round 33, M18: the scan's own week's weight sets lean mass; the weight since moves the fat
        scan_w = _paired_weight(entries, day(m["date"]))
        if scan_w is None or w is None:
            return m["value"], "measured"
        moved = 100 * (w - scan_w * (1 - m["value"] / 100)) / w
        # round 35 (A-9): a move out of 2–60% came from a weigh-in that can't be his; the scan's own figure stands
        return (moved if 2 <= moved <= 60 else m["value"]), "measured"
    waist = current(entries, "waist")
    if w is None or waist is None:
        return None, None

    def army(kg):
        return -26.97 - 0.12 * (kg / LB) + 1.99 * (waist["value"] / INCH)

    # round 25: the waist's own day's weight sets lean mass; the weight since moves the fat. Round 33 (H5): only a
    # weigh-in within the week around the waist's day, the nearest, the earlier on a tie
    tape_w = _paired_weight(entries, day(waist["date"]))
    # round 35 (A-11): past the waist's 28 days the weight since stops moving the fat; the weight shown on its 28th
    # day does, from the weigh-ins up to then
    limit = day(waist["date"]) + dt.timedelta(days=28)
    if today > limit:
        upto = [e for e in entries if e.get("metric") != "weight" or day(e["date"]) <= limit]
        w = weight_shown(upto, limit)[0] or w
    estimate = army(w) if tape_w is None else 100 * (w - tape_w * (1 - army(tape_w) / 100)) / w
    if estimate < 2:
        return None, None
    # round 25: lean mass counted no higher than FFMI 25 normalized to 1.80 m (Kouri 1995)
    height = current(entries, "height")
    if height is not None:
        h = height["value"] / 100
        most = (25 - 6.3 * (1.80 - h)) * h * h
        if w * (1 - estimate / 100) > most:
            estimate = 100 * (w - most) / w
    # round 33 (A-10): over 60%, after the lean cap, the equation is out of its people too
    return (estimate, "estimate") if 2 <= estimate <= 60 else (None, None)


def expected(home, today):
    """Everything card.numbers should say for this folder."""
    entries = effective(load(home), today)
    h = current(entries, "height")
    if h is None:
        return {"height_cm": None}
    i = ideal(h["value"])
    w, wkind = weight_shown(entries, today)
    bf, bfkind = body_fat(entries, today)
    out = {
        "height_cm": h["value"],
        "ideal": {k: i[k] for k in ("weight_kg", "lean_kg", "fat_kg", "ffmi", "bmi")},
        "ideal_sites": i["sites"],
        "weight_ideal_kg": i["weight_kg"],
        "weight_kg": w,
        "weight_kind": wkind,
        "body_fat_pct": bf,
        "body_fat_kind": bfkind,
        "phase": None,
    }
    gaps = {}
    for site in RATIO:
        e = current(entries, site)
        if e:
            gaps[site] = (e["value"] - i["sites"][site], e["value"] / i["sites"][site])
    out["tape_gap_cm"] = {k: v[0] for k, v in gaps.items()}
    out["tape_order"] = [k for k, _ in sorted(gaps.items(), key=lambda kv: (-kv[1][1], kv[0]))]
    out["tape_at_ideal"] = sorted(k for k, v in gaps.items() if abs(v[0]) < ALLOW_MM[k] / 10)
    if w is not None and bf is not None:
        fat = w * bf / 100
        lean = w - fat
        # D184: above the ideal lean the target is 13.5% of this body
        above = lean > i["lean_kg"]
        out.update(
            fat_kg=fat,
            lean_kg=lean,
            fat_to_lose_kg=fat - (lean * 0.135 / 0.865 if above else i["fat_kg"]),
            lean_to_gain_kg=i["lean_kg"] - lean,
            weight_ideal_kg=lean / 0.865 if above else i["weight_kg"],
        )
        if bf > 14.5:
            out["phase"] = "cut"
        elif lean < 0.98 * i["lean_kg"] or bf < 12.5:
            out["phase"] = "build"
        else:
            out["phase"] = "maintain"
    return out


# Pending Prompts 12.6, typed from the note: past twice each normal retest interval
OLD_AFTER_DAYS = {"tape": 28, "fitness": 182, "lab": 365, "weight": 14}


def is_old(kind, date, today):
    return (today - day(date)).days > OLD_AFTER_DAYS[kind]


def close(a, b, tol=1e-6):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b, strict=True))
    if isinstance(a, float) or isinstance(b, float):
        if a is None or b is None:
            return False
        return math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    return a == b


# ---- §5.2 lab conversions, from the blueprint's table: conventional × factor = SI ----

LAB_FACTOR = {
    "total_cholesterol": 0.02586,
    "ldl_c": 0.02586,
    "hdl_c": 0.02586,
    "non_hdl_c": 0.02586,
    "triglycerides": 0.01129,
    "glucose_fasting": 0.05551,
}


# D133 the common labs: conventional × factor = SI, from the standard SI conversion table
SI_FACTOR = {
    ("vitamin_d_25oh", "nmol/l"): 2.496,
    ("testosterone_total", "nmol/l"): 0.03467,
    ("hemoglobin", "mmol/l"): 0.6206,
    ("alt", "ukat/l"): 0.01667,
}
# same quantity, another name (or a power of ten): value in that unit × n = canonical
SAME = {
    "vitamin_d_25oh": {"ng/ml": 1},
    "tsh": {"miu/l": 1, "uiu/ml": 1, "mu/l": 1},
    "ferritin": {"ng/ml": 1, "ug/l": 1},
    "testosterone_total": {"ng/dl": 1, "ng/ml": 100},
    "egfr": {"ml/min/1.73m2": 1, "ml/min/1.73m²": 1, "ml/min/{1.73_m2}": 1, "ml/min": 1},
    "alt": {"u/l": 1, "iu/l": 1},
    "hemoglobin": {"g/dl": 1, "g/l": 0.1},
    # D163: hs-CRP in mg/L; 1 mg/dL is 10 mg/L
    "hs_crp": {"mg/l": 1, "mg/dl": 10},
}


def _common_lab(metric, value, u):
    if (metric, u) in SI_FACTOR:
        return value / SI_FACTOR[(metric, u)]
    if u in SAME.get(metric, {}):
        return value * SAME[metric][u]
    raise ValueError(f"{u} for {metric}")


def lab_canonical(metric, value, unit):
    """The canonical (conventional) value, or ValueError for a unit the metric refuses."""
    u = unit.lower().replace(" ", "").replace("µ", "u").replace("*", ".")
    u = u.removesuffix("(calculated)").removesuffix("(calc)")  # how the lab got it, never its unit (round 35, G-5)
    if metric in SAME:
        return _common_lab(metric, value, u)
    if metric == "hba1c":
        if u in ("%", "%oftotalhgb"):  # Quest's "% of total Hgb" is the NGSP percent
            return value
        if u == "mmol/mol":
            return 0.09148 * value + 2.152
    elif metric == "lpa_molar":
        if u == "nmol/l":
            return value
    elif u == "mg/dl":
        return value
    elif metric in ("apob", "lpa_mass") and u == "g/l":
        return value / 0.01
    elif u == "mmol/l" and metric in LAB_FACTOR:
        return value / LAB_FACTOR[metric]
    raise ValueError(f"{unit} for {metric}")


# ---- §6.9 notes ---------------------------------------------------------------------


def bp_note(readings, today):
    """readings: [(day, systolic, diastolic)]; 14 days, 4+ readings, 130/80 average."""
    recent = [r for r in readings if 0 <= (today - r[0]).days <= 13]
    s = [r[1] for r in recent if r[1] is not None]
    d = [r[2] for r in recent if r[2] is not None]
    return (len(s) >= 4 and sum(s) / len(s) >= 130) or (len(d) >= 4 and sum(d) / len(d) >= 80)


def _held(readings, today, over):
    """Round 29: the newest reading over a line holds it until the readings after it span a week on 3 days or more
    (a home average: 7 days, never fewer than 3, ESH 2023); the days after its own day (round 35, C1-14)."""
    past = sorted(r for r in readings if r[0] <= today)
    highs = [i for i, r in enumerate(past) if over(r)]
    if not highs:
        return False
    high = past[highs[-1]]
    after = {r[0] for r in past if r[0] > high[0]}
    return not (len(after) >= 3 and (max(after) - high[0]).days >= 7)


def bp_stop(readings, today):
    """Above 180/120 stops, held as _held says."""
    return _held(readings, today, lambda r: (r[1] or 0) > 180 or (r[2] or 0) > 120)


def bp_high(readings, today):
    """At or over 160/100 (grade 2): "See your doctor soon.", held the same way, never beside a stop."""
    return not bp_stop(readings, today) and _held(readings, today, lambda r: (r[1] or 0) >= 160 or (r[2] or 0) >= 100)


def kidney_failure(value, qualifier=None):
    """Round 36, M2: an eGFR under 15 is kidney failure (KDIGO 2024, G5), a stop; "<15" is in it, ">7" is not."""
    if qualifier in (">", ">=", "≥"):
        return False
    return value < 15 or (qualifier in ("<", "<=", "≤") and value <= 15)


def kidney_soon(value, qualifier=None):
    """Round 30, M5: an eGFR under 30 (G4–G5) gets "See your doctor soon." (KDIGO 2024 and 2012); a ">" may be under.
    Never beside kidney failure's stop, whose own line says to see a doctor."""
    if kidney_failure(value, qualifier):
        return False
    if qualifier == ">":
        return value + 1 < 30
    if qualifier in ("<", "<=", "≤"):
        return value <= 30
    return value < 30


# ---- D121 the plan brief's facts and nutrition numbers ---------------------------------


def to5(x):
    return 5 * int(x / 5 + 0.5)


def to50(x):
    return 50 * int(x / 50 + 0.5)


def protein_range(ideal_weight_kg):
    """1.6–2.2 g per kg of the ideal weight, to 5 g."""
    return to5(1.6 * ideal_weight_kg), to5(2.2 * ideal_weight_kg)


def kidney_protein(ideal_weight_kg, weight_kg=None):
    """D163: 0.8 g per kg of the ideal weight, to 5 g, under an eGFR of 60 (KDIGO 2024); of his own weight when it is
    less (round 37, R30-A-8)."""
    kg = ideal_weight_kg if weight_kg is None else min(ideal_weight_kg, weight_kg)
    return to5(0.8 * kg)


def site_over(site, gap_cm):
    """D131 with the site's own allowable error: over past twice it (D14's floor is the third reading's)."""
    return gap_cm > 2 * ALLOW_MM[site] / 10


def per_meal(low, high):
    """The protein range split over 3, 4 and 5 meals, each end to 5 g: [(meals, low, high)]."""
    return [(n, to5(low / n), to5(high / n)) for n in (3, 4, 5)]


def kidney_limited(value, qualifier=None):
    """D163 read by what the lab wrote: "<60" is under 60, ">59" is at least 60, ">45" and ">=59"
    may still be under it, so they stay on the safe side."""
    if qualifier in ("<", "<="):
        return value <= 60
    if qualifier == ">":
        return value + 1 < 60
    return value < 60


def activity_factor(days):
    return 1.2 if days == 0 else 1.375 if days <= 3 else 1.55 if days <= 5 else 1.725


def energy_range(lean_kg, days):
    """Katch–McArdle × the activity factor for the days a week, ±10 %, to 50 kcal."""
    mid = (370 + 21.6 * lean_kg) * activity_factor(days)
    return to50(mid * 0.9), to50(mid * 1.1)


def intake_range(lean_kg, days, cutting):
    """D184: with fat to lose under a waist priority, 500 kcal under the estimate's midpoint up to the
    midpoint, to 50 kcal, its low end never under resting energy (rounded up to 50, round 25); else the
    energy range."""
    if not cutting:
        return energy_range(lean_kg, days)
    rest = 370 + 21.6 * lean_kg
    mid = rest * activity_factor(days)
    floor = -(-rest // 50) * 50
    return max(to50(mid - 500), int(floor)), to50(mid)


def waist_change(readings):
    """readings: [(days_ago, value)], oldest first. (earlier, latest): the reading closest to
    28 days before the latest, within 7 days."""
    latest_ago, latest = readings[-1]
    best = None
    for ago, value in readings[:-1]:
        off = abs(ago - latest_ago - 28)
        if off <= 7 and (best is None or off < best[0]):
            best = (off, value)
    return None if best is None else (best[1], latest)


def trend(daily, today):
    """kg per week over 4 weeks: the latest ISO week's mean weight minus the mean 4 weeks before,
    ÷ 4. `daily` maps a date to that day's kg."""
    seen = [day for day in daily if day <= today]
    if not seen:
        return None
    latest = max(seen)
    this_monday = latest - dt.timedelta(days=latest.weekday())
    then_monday = this_monday - dt.timedelta(days=28)

    def mean(monday):
        days = [kg for day, kg in daily.items() if monday <= day < monday + dt.timedelta(days=7) and day <= today]
        return sum(days) / len(days) if days else None

    now, then = mean(this_monday), mean(then_monday)
    return None if now is None or then is None else (now - then) / 4


# ---- D164 the daily ideals, from the Daily Evidence (2026-11-02), judged on the 30-day mean ----

DAILY_IDEAL = {
    "resting_hr": ("at_most", 60),
    "bp_systolic": ("below", 120),
    "bp_diastolic": ("below", 80),
    "sleep_total": ("range", (7 * 60, 9 * 60)),
    "steps": ("at_least", 8000),
}
RHR_DOCTOR_AT_OR_BELOW = 30
LONG_SLEEP_MIN = 9 * 60


def mean_each_day_once(readings):
    """The 30-day mean of (day, rank, value) readings: the highest rank of each day, one value a day."""
    best = {}
    for day, rank, value in readings:
        if day not in best or rank >= best[day][0]:
            best[day] = (rank, value)
    return sum(value for _, value in best.values()) / len(best)


def _whole(x):
    return math.floor(x + 0.5)


def daily_met(metric, mean):
    """True or False on the mean shown in whole units; None for HRV (its own trend)."""
    if metric not in DAILY_IDEAL:
        return None
    kind, bound = DAILY_IDEAL[metric]
    v = _whole(mean)
    if kind == "at_most":
        return v <= bound
    if kind == "below":
        return v < bound
    if kind == "at_least":
        return v >= bound
    return bound[0] <= v < bound[1]


def rhr_doctor(mean):
    return _whole(mean) <= RHR_DOCTOR_AT_OR_BELOW


def long_sleep(mean_min):
    return _whole(mean_min) >= LONG_SLEEP_MIN
