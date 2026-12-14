"""The plan brief (D121): everything the plan's agent may use, computed by the engine and
nothing prescribed. The plan skill reads only plan-brief.json and the user's answers."""

import datetime as dt
import hashlib
import json
import math
import re

from . import (
    bodyfat,
    brief_fit,
    changelog,
    daily,
    details,
    dictionary,
    gaps,
    ideal,
    lab_stops,
    limit_rules,
    notes,
    parse,
    plan,
    plan_gear,
    profile,
    reference,
    trends,
    units,
    views_add,
    weekdays,
)
from .card import SOURCE_WORDS
from .clock import day_of
from .plan_text import numbers
from .record import written

# 2: the daily ideals (D164); 3: the doctor lines (D177); 4: the intake range (D184); 6: no units, generated_at,
# equipment_keys or commercial_gym, which nothing read (round 21); 7: `lean` (round 25); 8: `lean` is `hold`, since
# a man under his ideal weight holds it whatever his waist and is not lean, and a lab's `range_source` (round 29)
FORMAT = 8
FILE = "plan-brief.json"
TREND_DAYS = 28
# a tape check-in this close to 4 weeks earlier stands for it
TREND_SLACK_DAYS = 7
KATCH_BASE = 370
KATCH_PER_LEAN_KG = 21.6
# (most days a week, factor): the conventional activity multipliers (D121)
ACTIVITY = ((0, 1.2), (3, 1.375), (5, 1.55), (7, 1.725))
ENERGY_SPREAD = 0.10
# a deficit of about this much a day prevented lean-mass gains (Murphy 2022); fixed, whatever the fat to lose
INTAKE_UNDER_KCAL = 500
# no cut unless the weight and the waist are both over their ideals (round 29); lean is the waist at or under its
# ideal or an adult's BMI under the WHO's 18.5 (round 28)
LEAN_BMI_BELOW = 18.5
LEAN_LINE = "Your waist is at or under its ideal, so the plan must keep your weight steady: no cut."
# with no calorie figure: a thin frame's tape lean mass, and so the estimate, can sit well under what holds the weight,
# and no second equation is added unsourced (round 37, R33-A-7)
LEAN_BMI_LINE = "Your BMI is under 18.5, so the plan must keep your weight steady and name no calorie figure: no cut."
UNDER_WEIGHT_LINE = "Your weight is at or under its ideal, so the plan must build muscle at a steady weight: no cut."
# a doctor's word in Limits stands (round 33, M1)
NO_LOSS_LINE = "Your setup says not to lose weight, so the plan must keep your weight steady: no cut."
# round 30, M7: Ralph et al. 2022; Cook et al. 2016
EATING_DISORDER_LINE = (
    "Your setup names an eating disorder, so the plan must keep your weight steady and name no calorie figure: no cut. "
    "Plan any change in eating with your treatment team."
)
# 16 and 17: adult energy equations can underestimate a growing body's needs, so no calorie figure (round 25)
GROWING_FOOD = (
    "At 16–17 a plan must name no calorie figure: adult equations can underestimate what a growing body needs. "
    "Eat enough to recover and grow."
)
PROTEIN_G_PER_KG = (1.6, 2.2)
# the same rates per pound in a US brief (round 29, round 24 A8): 1.6 and 2.2 g per kg are 0.73 and 1.00 g per lb, and
# KDIGO's 0.8 g per kg is 0.36 g per lb
PER_MASS = {
    "us": {"range": "0.7–1.0 g per lb", "kidney": "0.36 g per lb"},
    "metric": {"range": "1.6–2.2 g per kg", "kidney": "0.8 g per kg"},
}
MEALS = (3, 4, 5)
# D163: under an eGFR of 60, 0.8 g per kg of body weight (KDIGO 2024), counted on the ideal weight, or on his own weight
# when that is less: a light man got about 1.1 g per kg of his own (round 37, R30-A-8)
KIDNEY_EGFR_BELOW = 60
KIDNEY_G_PER_KG = 0.8
KIDNEY_LINE = (
    "Your eGFR is under 60, so your protein range is moderate. Creatinine-based eGFR can read under the true "
    "value in muscular people or with creatine; a cystatin C test can check it. Consider checking "
    "with your doctor."
)


# a scale's reading of these is kept in Records and never used (D144, K6)
SCALE_MEASURES = ("body_fat_pct", "lean_mass")
WEIGHT_KIND = {"mean7": "7-day average", "latest": "latest"}
# how far back a lab or a fitness test shows, past its latest (B15)
HISTORY_VALUES = 3


def round_to(x, step):
    return step * math.floor(x / step + 0.5)


def brief_id(brief):
    """sha256 of the brief with sorted keys and no whitespace, without brief_id and generated_at."""
    body = {k: v for k, v in brief.items() if k not in ("brief_id", "generated_at")}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---- facts --------------------------------------------------------------------------


def waist_change(record):
    """(earlier entry, latest entry): the waist about 4 weeks before the latest, or None."""
    rows = record.of("waist")
    if len(rows) < 2:
        return None
    last = rows[-1]
    end = day_of(last["date"])
    best = None
    for e in rows[:-1]:
        off = abs((end - day_of(e["date"])).days - TREND_DAYS)
        if off <= TREND_SLACK_DAYS and (best is None or off < best[0]):
            best = (off, e)
    return None if best is None else (best[1], last)


def weight_weeks(record, today):
    """(the week 4 weeks before the latest, the latest week), or None."""
    rows = trends.weekly_means(record, today, weeks=26)
    if not rows:
        return None
    last = rows[-1]
    target = (dt.date.fromisoformat(last["week_start"]) - dt.timedelta(days=TREND_DAYS)).isoformat()
    for r in rows:
        if r["week_start"] == target:
            return r, last
    return None


def _week_text(week):
    return f"week of {week['week_start']}, {changelog.plural(week['days'], 'day')}"


def _signed(text_of, value):
    """The sign after rounding: a change that rounds to zero has none, never "−0.0 in" (M-85)."""
    text = text_of(abs(value))
    return (("+" if value > 0 else "−") if any(numbers(text)) else "") + text


def trends_block(v):
    out = {"waist": None, "weight": None}
    w = waist_change(v.record)
    if w:
        a, b = w
        out["waist"] = (
            f"{_signed(v.length, b['value'] - a['value'])} over 4 weeks "
            f"({v.length(a['value'])} on {str(a['date'])[:10]} → {v.length(b['value'])} on {str(b['date'])[:10]})"
        )
    weeks = weight_weeks(v.record, v.today)
    if weeks:
        a, b = weeks
        out["weight"] = (
            f"{_signed(v.mass, b['mean_kg'] - a['mean_kg'])} over 4 weeks "
            f"(weekly averages, {_week_text(a)} → {_week_text(b)})"
        )
    return out


def activity_factor(days):
    for most, factor in ACTIVITY:
        if days <= most:
            return factor
    return ACTIVITY[-1][1]


def kidney_limited(record):
    """The latest eGFR (a cystatin C one first on its day) is under 60 (D163), read by what the lab
    wrote: "<60" is under it, ">59" is not, and ">45" or ">=59" may be, so they stay capped."""
    egfr = views_add.latest_lab(record, "egfr")
    if egfr is None:
        return False
    value, qualifier = egfr["value"], egfr.get("qualifier")
    if qualifier in ("<", "<="):
        return value <= KIDNEY_EGFR_BELOW
    if qualifier == ">":
        return value + 1 < KIDNEY_EGFR_BELOW
    return value < KIDNEY_EGFR_BELOW


def per_meal(low, high):
    """The same range split over 3, 4 and 5 meals, to 5 g: arithmetic on the approved range, with
    the count in the text so the reader can add it up (5-review item 6). The agent picks the row."""
    out = []
    for meals in MEALS:
        a, b = round_to(low / meals, 5), round_to(high / meals, 5)
        text = f"{units.num(a)}–{units.num(b)} g a meal across {meals} meals"
        out.append({"meals": meals, "low": a, "high": b, "text": text})
    return out


def kidney_weight(v, ideal_kg, of_ideal):
    """(kg, its words): the weight the kidney cap counts, the ideal or his own when it is less (R30-A-8)."""
    weight = v.body.get("weight")
    if weight is None or weight["kg"] >= ideal_kg:
        return ideal_kg, of_ideal
    return weight["kg"], f"of your weight ({units.mass_text(weight['kg'], v.sys, 1)})"


def _protein(low, high, text, basis, kidney="", per_meal=(), **more):
    return {
        "low": low,
        "high": high,
        "text": text,
        "basis": basis,
        "kidney": kidney,
        "per_meal": list(per_meal),
        **more,
    }


def protein(v):
    """1.6–2.2 g per kg of the ideal weight, or 0.8 g/kg with the kidney line under an eGFR of 60.
    No split under the cap: a rounded split could sum past a safety number (Q50)."""
    ideal_kg = v.body["ideal"]["weight_kg"]
    of_ideal = f"of the ideal weight for your height ({units.mass_text(ideal_kg, v.sys, 1)})"
    # a doctor's ceiling in Limits is the figure where it is lower than the range's top (round 33, M1), and lower than
    # the kidney cap's too: the lower of the two wins (round 35, H3: an eGFR on record replaced a 40 g ceiling by 75 g)
    ceiling = limit_rules.protein_cap(profile.limits_text(profile.load(v.store)))
    if kidney_limited(v.record):
        kg, of_whom = kidney_weight(v, ideal_kg, of_ideal)
        cap = round_to(KIDNEY_G_PER_KG * kg, 5)
        basis = f"{PER_MASS[v.sys]['kidney']} {of_whom}, for an eGFR under 60 (KDIGO 2024)"
        if ceiling is not None and ceiling < cap:
            cap, basis = ceiling, "the ceiling in Your setup's Limits, under the kidney cap"
        return _protein(cap, cap, f"{units.num(cap)} g a day", basis, KIDNEY_LINE)
    # a protein order in Limits that names no ceiling the check reads: no figure, a floor least of all (round 40, M6)
    order = limit_rules.protein_order(profile.limits_text(profile.load(v.store)))
    if order:
        basis = f'a protein order in Your setup that Vitruvian can\'t read ("{order}"): name no protein figure'
        return _protein(None, None, "", basis, unread=order)
    lo, hi = (round_to(g * ideal_kg, 5) for g in PROTEIN_G_PER_KG)
    if ceiling is not None and ceiling < hi:
        lo, hi = min(lo, ceiling), ceiling
        said = f"{units.num(hi)} g a day" if lo == hi else f"{units.num(lo)}–{units.num(hi)} g a day"
        return _protein(lo, hi, said, "the ceiling in Your setup's Limits")
    said = f"{units.num(lo)}–{units.num(hi)} g a day"
    return _protein(lo, hi, said, f"{PER_MASS[v.sys]['range']} {of_ideal}", per_meal=per_meal(lo, hi))


def resting_kcal(lean_kg):
    """Katch–McArdle at rest, before the activity factor."""
    return KATCH_BASE + KATCH_PER_LEAN_KG * lean_kg


def cuts(v):
    """A waist priority with fat to lose: the intake range is a cut (D184). A plan is flagged when this flips (round
    65)."""
    return priority(v) == "waist" and any(numbers(gaps_block(v)["fat_to_lose"]))


def intake(v, mid, energy, lean_kg):
    """What a plan may state to eat (D184): up to 500 kcal under the estimate's midpoint with fat to lose
    under a waist priority, never under the person's own resting energy (round 25), else the energy range
    itself. A surplus has no evidence here yet."""
    low, high = energy["low"], energy["high"]
    basis = "your daily energy estimate"
    if cuts(v):
        floor = math.ceil(resting_kcal(lean_kg) / 50) * 50
        low, high = max(round_to(mid - INTAKE_UNDER_KCAL, 50), floor), round_to(mid, 50)
        basis = (
            f"up to {INTAKE_UNDER_KCAL} kcal a day under the middle of your daily energy estimate, "
            "never under your resting energy"
        )
    return {
        "low": low,
        "high": high,
        "text": f"{units.num(low)}–{units.num(high)} kcal a day",
        "basis": basis,
    }


def nutrition(v, prof):
    """The numbers a plan may use for food (D121, D184); the energy range needs days per week."""
    b = v.body
    out = {"energy_kcal_per_day": None, "intake_kcal_per_day": None, "protein_g_per_day": None, "growing": ""}
    out["protein_g_per_day"] = protein(v)
    if details.growing(v.store, v.today):
        return out | {"growing": GROWING_FOOD}
    # an eating disorder in Your setup, or a BMI under 18.5: no energy or intake figure to quote (round 30, M7; R33-A-7)
    if profile.eating_disorder(prof) or thin(v):
        return out
    days = (prof or {}).get("days_per_week")
    if b["gaps"] is None or days is None:
        return out
    lean = b["gaps"]["lean_kg"]
    factor = activity_factor(days)
    mid = resting_kcal(lean) * factor
    elo, ehi = round_to(mid * (1 - ENERGY_SPREAD), 50), round_to(mid * (1 + ENERGY_SPREAD), 50)
    out["energy_kcal_per_day"] = {
        "low": elo,
        "high": ehi,
        "text": f"{units.num(elo)}–{units.num(ehi)} kcal a day",
        "label": "estimate",
        # in the brief's own unit, as every other mass in it (round 33, A-9: "77.7 kg" beside "171.3 lb")
        "basis": f"Katch–McArdle from lean mass {v.mass(lean)} × {factor:g} "
        f"for {changelog.plural(days, 'training day')} a week (training days, not their minutes), ±10%",
    }
    out["intake_kcal_per_day"] = intake(v, mid, out["energy_kcal_per_day"], lean)
    return out


AT_IDEAL = "at ideal"
# the waist is its own priority; no catalog exercise targets these, and training can't change them
NOT_A_FOCUS = ("waist", "wrist", "ankle", "arm_span")
# a site is over its ideal past twice its allowable error, as the waist's priority is (D129, D131)
OVER_ERRORS = 2


def site_status(row, under):
    """ "over" past twice the allowable error above the ideal, "under" when a plan may build it
    (below the ideal past its allowable error), else "at" (D131). The site's own allowable: D14
    scopes the 5 mm floor to the third reading (K11)."""
    if row["gap_cm"] > OVER_ERRORS * dictionary.get(row["id"])["ansur_allowable_mm"] / 10:
        return "over"
    return "under" if under else "at"


def gap_text(v, r):
    """A site's gap with its sign; one that rounds to zero is at ideal (M-85)."""
    shown = _signed(v.length, v.gap(r))
    return shown if shown[0] in "+−" and not r["at_ideal"] else AT_IDEAL


def sites(v):
    """Waist first, then the other measured sites, then the rest with their ideal only."""
    b = v.body
    under = set(gaps.focus_ids(b["tape"]))
    measured = {r["id"]: r for r in b["tape"]}
    order = ["waist"] + [r["id"] for r in b["tape"] if r["id"] != "waist"]
    order += [s for s in dictionary.TAPE_SITES if s not in order]
    out = []
    for sid in order:
        r = measured.get(sid)
        row = {
            "id": sid,
            "label": dictionary.get(sid)["label"],
            "ideal": v.length(b["ideal"]["sites"][sid]),
            "you": None,
            "gap": None,
            "date": None,
            "pct_of_ideal": None,
            "focus_allowed": False,
            "status": None,
        }
        if r:
            row.update(
                you=v.length(r["you_cm"]),
                gap=gap_text(v, r),
                date=r["date"],
                pct_of_ideal=units.num(r["pct"], 0) + "%",
                focus_allowed=sid in under and sid not in NOT_A_FOCUS,
                status=site_status(r, sid in under),
            )
        out.append(row)
    return out


def body_fat(v):
    bf = v.body["body_fat"]
    if bf is None:
        return None
    if bf["kind"] == "measured":
        pct, label = units.num(bf["pct"], 1) + "%", measured_label(v)
    else:
        label = "estimate from waist and weight, on average about 3 points under a DEXA scan"
        # the FFMI cap moved it (round 29, review A5)
        label += ", lean mass counted up to an FFMI of 25" if bf.get("capped") else ""
        pct = units.num(bf["pct"], 0) + "%"
    ideal_pct = units.num(v.body["ideal"]["body_fat_pct"], 1) + "%"
    return {"pct": pct, "label": label, "ideal": ideal_pct, "date": bf["date"]}


def measured_label(v):
    """ "measured: DEXA scan, 2026-11-09", or, where the weight since moved its figure, the scan's own beside it: a
    12.0% scan read "measured" at 14.7% after 2.5 kg on the scale (round 38, A-5)."""
    bf = v.body["body_fat"]
    said = f"{SOURCE_WORDS[bf['method']]}, {bf['date']}"
    if not bf.get("since"):
        return f"measured: {said}"
    scan = units.num(bodyfat.latest_measured(v.record)["value"], 1)
    return f"{said} measured {scan}%; this figure is that scan moved by your weight since"


def gap_amount(kg, sysname, digits):
    """ "none" at zero, as the card says it, so the agent and the person read one word (M-86)."""
    text = units.mass_text(max(kg, 0), sysname, digits)
    return text if any(numbers(text)) else "none"


def gaps_block(v):
    g = v.body["gaps"]
    if g is None:
        return None
    measured = v.body["body_fat"]["kind"] == "measured"
    digits = 1 if measured else 0
    return {
        "fat_to_lose": gap_amount(g["fat_to_lose_kg"], v.sys, digits),
        "muscle_to_build": gap_amount(g["lean_to_gain_kg"], v.sys, digits),
        "lean_mass": units.mass_text(g["lean_kg"], v.sys, digits),
        # the anchors, for display: none is computed here and none moves (Q15)
        "ideal_lean_mass": units.mass_text(v.body["ideal"]["lean_kg"], v.sys, digits),
        "ideal_ffmi": units.num(v.body["ideal"]["ffmi"], 1),
        "basis": _basis(v.body["body_fat"]),
        "date": v.body["body_fat"]["date"],
    }


def _basis(bf):
    if bf["kind"] != "measured":
        return "the tape estimate, on average about 3 points under a DEXA scan"
    return "measured body fat moved by your weight since" if bf.get("since") else "measured body fat"


def brief_gaps(v):
    """The gaps a plan may quote: at 16 and 17 never the fat to lose, since a growing body's plan is no fat loss
    (round 28, review #9: "Drop 11.2 lb by eating smaller portions" quoted it), nor with an eating disorder named, whose
    plan holds the weight (round 35, M6: "You carry 9.2 lb of fat" passed in its summary), nor at a BMI under 18.5,
    whose plan holds it too (round 38, A-4: its plan had to account for "1 kg" of fat to lose)."""
    g = gaps_block(v)
    if g is None:
        return g
    held = profile.eating_disorder(profile.load(v.store)) or thin(v)
    if not details.growing(v.store, v.today) and not held:
        return g
    return {k: val for k, val in g.items() if k != "fat_to_lose"}


# a real gap, not tape noise: twice the waist's allowable error (2 x 1.2 cm, about 1 in) (D129)
PRIORITY_ERRORS = 2


def thin(v):
    """An adult's BMI under 18.5 (WHO's line, which the hold already reads): no calorie figure, whatever else holds the
    plan (round 40, M8: "not to lose weight" won the hold, and the brief named 1,950–2,400 kcal at a BMI of 17)."""
    b = v.body
    if b["height_cm"] is None or b["weight"] is None or details.growing(v.store, v.today):
        return False
    return b["weight"]["kg"] / (b["height_cm"] / 100) ** 2 < LEAN_BMI_BELOW


def hold(v):
    """Why the plan holds the weight, or "" (round 29, superseding round 28's cut rule): a cut only when the weight is
    over its ideal (the ideal's, or his own lean mass at 13.5% when that is more, D184) and the waist over its own.
    Lean is the waist at or under its ideal (0.445 × height, the anchor) or an adult's BMI under 18.5, and is said
    first; a man under his ideal weight with his waist over it is short of muscle, not lean, and builds it at a
    steady weight."""
    b = v.body
    # at 16 and 17 the plan is "growing", and an adult's rules don't apply (round 25)
    if b["height_cm"] is None or details.growing(v.store, v.today):
        return ""
    if profile.eating_disorder(profile.load(v.store)):
        return EATING_DISORDER_LINE
    # a BMI under 18.5 first, with no calorie figure: a thin man's waist is nearly always at its ideal, and the waist's
    # line named one (round 38, M11); and before "not to lose weight", whose line named one too (round 40, M8)
    if thin(v):
        return LEAN_BMI_LINE
    if limit_rules.no_weight_loss(profile.limits_text(profile.load(v.store))):
        return NO_LOSS_LINE
    waist = next((r for r in b["tape"] if r["id"] == "waist"), None)
    if waist is not None and waist["gap_cm"] <= 0:
        return LEAN_LINE
    if b["weight"] is None:
        return ""
    if b["weight"]["kg"] <= b["weight_ideal_kg"]:
        return UNDER_WEIGHT_LINE
    return ""


def priority(v):
    """ "growing" at 16 and 17; "waist" when the waist is over its ideal by more than twice its allowable error
    and nothing holds the weight; else "hold" (D125, D129, round 25, round 29)."""
    if details.growing(v.store, v.today):
        return "growing"
    if hold(v):
        return "hold"
    waist = next((r for r in v.body["tape"] if r["id"] == "waist"), None)
    if waist is not None and waist["gap_cm"] > PRIORITY_ERRORS * dictionary.allowable_cm("waist"):
        return "waist"
    return "hold"


# what a plan needs from the catalog; plan-check reads equipment, loads and isolation from the catalog
CATALOG_KEYS = ("id", "name", "kind", "targets", "outdoor")


def exercises(prof, over):
    """The catalog exercises the saved setup allows, each marking the limits it loads (D126) and
    whether it isolates a site over its ideal, which plan-check refuses (D131)."""
    if not prof:
        return []
    have = profile.available(prof)
    limits = {lim["body_part"] for lim in prof.get("limit_parts") or []}
    moves = profile.limit_moves(profile.limits_text(prof))
    # a doctor's cap leaves out a lift that can't go under it, as a 45 lb bar under 20 lb (round 25), and a ban leaves
    # out what Limits rules out by name: "No deadlifts" (round 28, review #6)
    bans = limit_rules.bans(profile.limits_text(prof))
    # and a move it rules out: "No jumping" leaves out the box jump (round 32)
    move_bans = limit_rules.move_bans(profile.limits_text(prof))
    out = []
    for e in profile.exercises().values():
        names = profile.entry_names(e)
        cap = plan_gear.limit_cap_lb(prof, names)
        floor = plan_gear.lightest_lb(e, prof, profile.exercises()) if cap is not None else None
        if (floor is not None and floor > cap + plan_gear.LOAD_SLACK) or limit_rules.banned(e["name"], bans):
            continue
        if any(limit_rules.move_banned(n, move_bans) for n in names):
            continue
        # gear of no known weight can't be held to a cap: a trap bar, a Smith machine, a leg press (round 30, H2)
        if cap is not None and plan_gear.unknown_weight(e):
            continue
        if set(e["equipment"]) <= have:
            out.append(
                {
                    **{k: e[k] for k in CATALOG_KEYS},
                    "no_rir": bool(e.get("no_rir")),
                    "loads_limit": profile.limit_hits(e["loads"], names, limits, moves),
                    "isolates_over_ideal": bool(e["isolation"] and e["targets"] in over),
                }
            )
    return out


def stop_flags(v):
    """The stops: a blood-pressure reading above 180/120, and a symptom Your setup names (round 28, review #5)."""
    stop = notes.bp_stop(v.record, v.today, v.sys, iso=True)
    out = [{"id": "blood_pressure", "text": stop}] if stop else []
    symptom = profile.symptom_stop(profile.load(v.store))
    out += [{"id": "symptom", "text": symptom}] if symptom else []
    # a lab in the range that defines a condition, as its typed words are (round 35, M2), and a waist kept over twice
    # its ideal (round 37, R24-A6)
    lab = lab_stops.lab_stop(v, iso=True)
    waist = lab_stops.waist_stop(v, iso=True)
    return out + ([{"id": "lab", "text": lab}] if lab else []) + ([{"id": "waist", "text": waist}] if waist else [])


def previous(p):
    """The plan the brief follows, as the agent reads it; None for a first plan."""
    if not p:
        return None
    out = {k: p.get(k) for k in ("start_date", "focus", "progression", "habits", "food", "summary")}
    # names only: the old doses are not there to copy (B7)
    out["sessions"] = [
        {"name": s.get("name"), "exercises": [e.get("name") for e in s.get("exercises") or []]}
        for s in p.get("sessions") or []
    ]
    return out


def text_of_value(v, metric):
    """How a metric's stored value reads in a change: tape and weight as their own rows do."""
    if metric == "weight":
        return v.mass
    if metric in dictionary.TAPE_SITES:
        return v.length
    return lambda value: units.value_text(metric, value, v.sys)


def change_since(v, metric, start, rows=None):
    """The metric's change from its last entry on or before `start` to its latest, as text
    ("−0.8 in (36.1 in on 2026-10-01 → 35.3 in on 2026-11-01)"); None without both (D160)."""
    rows = v.record.of(metric) if rows is None else rows
    before = [e for e in rows if day_of(e["date"]) <= start]
    if not before or not rows or day_of(rows[-1]["date"]) <= day_of(before[-1]["date"]):
        return None
    a, b = before[-1], rows[-1]
    text_of = text_of_value(v, metric)
    return (
        f"{_signed(text_of, b['value'] - a['value'])} "
        f"({text_of(a['value'])} on {_iso_day(a)} → {text_of(b['value'])} on {_iso_day(b)})"
    )


def since_previous_plan(v, p):
    """Waist, weight, every other site, each fitness test and a measured body fat from the previous
    plan's start date to now, computed here; None without a previous plan (D160, B17). Labs show
    theirs in `history`. A scale's body fat is never used (D144), so it is no end of a change."""
    if not p:
        return None
    start = dt.date.fromisoformat(p["start_date"])
    sites_changed = []
    for sid in dictionary.TAPE_SITES:
        change = change_since(v, sid, start) if sid != "waist" else None
        if change is not None:
            sites_changed.append({"id": sid, "label": dictionary.get(sid)["label"], "change": change})
    tests = [(m, change_since(v, m, start)) for m in dictionary.ids_in("fitness")]
    return {
        "start_date": p["start_date"],
        "waist": change_since(v, "waist", start),
        "weight": change_since(v, "weight", start),
        "sites": sites_changed,
        "fitness": [{"id": m, "label": dictionary.get(m)["label"], "change": c} for m, c in tests if c is not None],
        "body_fat": change_since(v, "body_fat_pct", start, bodyfat.measured_rows(v.record)),
    }


def _iso_day(entry):
    return str(entry["date"])[:10] if entry else None


def history(v, metric, latest, text_of):
    """The last few values before `latest`, newest first, one a day (B15). Old numbers: plan-check
    won't trace them, so the agent reads the direction and can't quote one as today's."""
    if latest is None:
        return []
    days = v.record.daily(metric)
    earlier = sorted(d for d in days if d < day_of(latest["date"]))[-HISTORY_VALUES:]
    return [{"value": text_of(days[d]), "date": d.isoformat()} for d in reversed(earlier)]


def body_measures(v):
    """The body measures that are not tape sites (height, weight, body fat, lean mass), each as
    the record's latest: the brief carries the whole index (D160)."""
    out = []
    for mid in dictionary.ids_in("body"):
        last = bodyfat.latest_measured(v.record, mid) if mid in SCALE_MEASURES else v.record.current(mid)
        if mid in dictionary.TAPE_SITES or last is None:
            continue
        out.append(
            {
                "id": mid,
                "label": dictionary.get(mid)["label"],
                "latest": units.value_text(mid, last["value"], v.sys),
                "date": _iso_day(last),
            }
        )
    return out


def fitness(v):
    """Every fitness test with its latest, date and ideal; null when not done yet (D160)."""
    out = []
    for r in views_add.fitness_rows(v):
        last = v.record.current(r["id"])
        date = _iso_day(last)
        out.append(
            {
                "id": r["id"],
                "label": r["label"],
                "latest": r["latest"] if r["measured"] else None,
                "date": date,
                "ideal": r["ideal"],
                "unit": dictionary.get(r["id"])["canonical_unit"],
                # null until tested; every test's ideal is a floor, judged at the precision it is shown (review A7)
                "met": fitness_met(r["id"], last["value"], v.sys) if last else None,
                "history": history(v, r["id"], last, lambda e, m=r["id"]: units.value_text(m, e["value"], v.sys)),
            }
        )
    return out


def fitness_met(mid, value, sysname):
    """Met the way it reads: a VO₂ max of 54.6 shows as 55, its ideal, and counts as met (review A7, round 25)."""
    decimals = dictionary.get(mid)["display"][sysname]["decimals"]
    return units.round_half_up(value, decimals) >= dictionary.ideal_value(mid, ideal.MALE)


def wearables(v):
    """Each daily metric's latest, its ISO date and its 30-day mean (D163: ISO dates)."""
    out = []
    for r in views_add.daily_rows(v):
        days = [_iso_day(v.record.current(mid)) for mid in views_add.ROW_METRICS.get(r["id"], (r["id"],))]
        out.append(
            {
                "id": r["id"],
                "label": r["label"],
                # Health dates the row; the brief keeps the latest value too (D166)
                "latest": with_unit(r["id"], views_add.latest_text(v, r["id"])),
                "date": max(d for d in days if d),
                "mean_30_days": with_unit(r["id"], r["mean30"]) if r["mean30"] != views_add.NO_AVERAGE else None,
                # an HRV kind past its window is old: its numbers are never cited, nor stand for the other (round 26)
                "old": r["old"],
            }
        )
    return out


def _threshold(r):
    """A daily ideal's numbers in the units the brief shows: hours for sleep, else as stored."""
    if r["direction"] == "range":
        return {"low": r["low"] / 60, "high": r["high"] / 60, "unit": "h"}
    if r["direction"] == "own_trend":
        return None
    return {"value": r["value"], "unit": r.get("unit_text") or r.get("brief_unit", "")}


def with_unit(mid, text):
    """A daily value as the brief carries it: steps say "steps", so a plan's "8,000 steps" traces
    by its unit (D165); Health shows the bare count."""
    unit = (daily.rule(mid) or {}).get("brief_unit")
    return f"{text} {unit}" if unit and text else text


def daily_ideals(v):
    """Each daily metric's ideal, direction, 30-day mean, met or not (null for HRV and without a
    mean), the sleep soft flag and the resting heart rate's doctor line (D164)."""
    evidence = reference.sources()["metrics"]
    out = []
    for mid in dictionary.ids_in("daily"):
        j = daily.judged(v.record, mid, v.today)
        out.append(
            {
                "id": mid,
                "label": dictionary.get(mid)["label"],
                "ideal": j["ideal"],
                "direction": j["direction"],
                "threshold": _threshold(daily.rule(mid)),
                "mean_30_days": with_unit(mid, units.value_text(mid, j["mean"], v.sys))
                if j["mean"] is not None
                else None,
                # `met` stands on any count; no sourced minimum exists (Q26, E4)
                "readings_30_days": len(daily.readings_30(v.record, mid, v.today)),
                "met": j["met"],
                "soft_flag": j["soft_flag"],
                "doctor": j["doctor"],
                "trend": j["trend"],
                "note": evidence[mid]["note"],
            }
        )
    return out


def lab_written(entry):
    """A lab's value and unit as the lab wrote them; D174's one spelling per unit is the window's."""
    shown = written(entry)
    return f"{views_add.as_written(entry, shown)} {shown.get('unit') or entry['unit']}".strip()


def labs(v):
    """Each lab as the lab wrote it, with its role (outcome, gate or context) and the evidence note
    for the plan, from data/sources.json (D163)."""
    evidence = reference.sources()["metrics"]
    out = []
    for r in views_add.lab_rows(v):
        entry = views_add.latest_lab(v.record, r["id"])
        out.append(
            {
                "id": r["id"],
                "label": r["label"],
                "as_written": lab_written(entry),
                # every date in the brief is ISO (D163)
                "date": _iso_day(entry),
                # only a range: never a document's words as the lab's (round 25, review #6); with none printed, a
                # gate lab's fallback (round 29, review #14)
                "range": _range_shown(entry),
                "range_status": range_status(entry),
                "range_source": range_source(entry),
                "role": evidence[r["id"]]["role"],
                # a gate lab's note is a condition ("Outside the lab's range: ..."): within its range it says nothing
                # true, so it is left out (round 28, review "Mine": TSH 2.1 carried it)
                "note": "" if _gate_in_range(evidence[r["id"]], entry) else evidence[r["id"]]["note"],
                "history": history(v, r["id"], entry, lab_written),
            }
        )
    return out


def _gate_in_range(evidence, entry):
    return evidence["role"] == "gate" and range_status(entry) == "in"


# a number as a report prints it, ".4" and "4." included, and any dash between two (round 35, A-4: "13.5—17.5" was
# shown and never read, so the hemoglobin gate fell back to Vitruvian's own range in silence)
RANGE_NUMBER = r"(\d+(?:\.\d*)?|\.\d+)"
RANGE_BETWEEN = re.compile(rf"^\s*{RANGE_NUMBER}\s*[-–—‒−]\s*{RANGE_NUMBER}\s*$")
RANGE_SIDE = re.compile(rf"^\s*(<=|>=|≤|≥|<|>)\s*{RANGE_NUMBER}\s*$")


def fallback_range(mid):
    """A gate lab's range for a document that printed none (round 29, review #14): hemoglobin 13.0 g/dL or more,
    WHO's 2024 cutoff for men, and TSH 0.45–4.5 mIU/L, each with its sources in data/sources.json; None for any
    other lab. In the canonical unit, so read against the canonical value."""
    return (reference.sources()["metrics"].get(mid) or {}).get("fallback_range")


def _fallback_text(entry):
    fallback = None if _printed_status(entry) else fallback_range(entry["metric"])
    return fallback["text"] if fallback else ""


def _range_shown(entry):
    """The printed range, or a gate lab's fallback when the report printed none, or one that can't be read."""
    if _printed_status(entry) or not fallback_range(entry["metric"]):
        return units.lab_range(entry["metric"], entry.get("lab_range"))
    return _fallback_text(entry)


def range_source(entry):
    """ "lab" for a range the document printed and Vitruvian reads, "fallback" for a gate lab's own, else ""."""
    if _printed_status(entry):
        return "lab"
    if fallback_range(entry["metric"]):
        return "fallback"
    return "lab" if entry.get("lab_range") else ""


def _fallback_status(entry):
    fallback = fallback_range(entry["metric"])
    if fallback is None or not isinstance(entry.get("value"), (int, float)):
        return ""
    value = entry["value"]
    if value < fallback["low"]:
        return "under"
    if fallback.get("high") is not None and value > fallback["high"]:
        return "over"
    return "in"


DECIMAL_COMMA = re.compile(r"(?<![\d.,])0,\d|(?<![\d.,])\d{1,3},(?:\d{1,2}|\d{4,})\b")


def _range_numbers(metric, text):
    """(the range with its unit taken out and its decimal commas read, the unit it names or None): "13,5-17,5 g/dL"
    is 13.5-17.5 in g/dL (round 30, H5: a range printed with its unit, or a comma, switched the gate off)."""
    unit = None
    for spelling in sorted((dictionary.get(metric) or {}).get("accept_units") or {}, key=len, reverse=True):
        pattern = re.compile(re.escape(spelling), re.IGNORECASE)
        if pattern.search(text):
            unit, text = spelling, pattern.sub(" ", text)
            break
    # a comma before three digits is a thousands mark, unless the range writes a decimal comma elsewhere: "0,450" can
    # only be one, and so its other end is too (round 33, A-6: "0,450-4,500" read as 450–4500, a fine TSH "under")
    if not DECIMAL_COMMA.search(text):
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return re.sub(r"(?<=\d),(?=\d)", ".", text), unit


def _canonical(metric, unit):
    """A number in this unit in the metric's canonical one, or as it is when the unit is none it accepts."""
    if unit is not None and units.accepted(metric, unit) is not None:
        return lambda x: units.to_canonical(metric, x, unit)
    return lambda x: x


def _written_value(entry):
    """The value as the document wrote it, or the person's fix: "11,2" is 11.2 (round 30, H5); None when unread."""
    said = str(written(entry).get("value", entry["value"]))
    got = parse.number(said, "us") or parse.number(said, "metric")
    return got[0] if got else None


def _printed_status(entry):
    """ "under", "in" or "over" the range the report printed, or "" when it printed none Vitruvian can read. Both are
    read in the metric's canonical unit when their units are known: "135-175 g/L" against 7.4 g/dL is under."""
    text, unit = _range_numbers(entry["metric"], entry.get("lab_range") or "")
    if not text.strip():
        return ""
    value = _written_value(entry)
    if value is None:
        return ""
    said_unit = written(entry).get("unit") or entry.get("unit")
    value = _canonical(entry["metric"], said_unit)(value)
    bound = _canonical(entry["metric"], unit or said_unit)
    between = RANGE_BETWEEN.match(text)
    if between:
        low, high = bound(float(between.group(1))), bound(float(between.group(2)))
        return "under" if value < low else "over" if value > high else "in"
    side = RANGE_SIDE.match(text)
    if side is None:
        return ""
    limit = bound(float(side.group(2)))
    if side.group(1) in ("<", "<=", "≤"):
        return "in" if value <= limit else "over"
    return "in" if value >= limit else "under"


def range_status(entry):
    """ "under", "in" or "over" the lab's own printed range, with its unit and its decimal mark read; with none
    printed, or one Vitruvian can't read, a gate lab's fallback (round 29; round 30, H5); "" when neither can be read.
    A fact about the printout, never a judgment, and for the agent only."""
    return _printed_status(entry) or _fallback_status(entry)


# one lab under two ids, by its unit: either answers for both (D163)
SAME_LAB = {"lpa_mass": "lpa_molar", "lpa_molar": "lpa_mass"}


def labs_not_measured(v):
    """Labs with no value yet, so an absent lab never reads as a fine one (M-50)."""
    held = {m for m in dictionary.ids_in("labs") if views_add.latest_lab(v.record, m)}
    held |= {SAME_LAB[m] for m in held if m in SAME_LAB}
    return [{"id": m, "label": dictionary.get(m)["label"]} for m in dictionary.ids_in("labs") if m not in held]


def weight_block(v):
    """The weight a plan quotes, with what kind it is and how old (M-40). `date` is the last
    weigh-in, which a 7-day average ends on."""
    shown = v.body["weight"]
    date = _iso_day(v.record.current("weight"))
    return {
        "you": v.mass(shown["kg"]) if shown else None,
        "kind": WEIGHT_KIND[shown["kind"]] if shown else None,
        "date": date,
        "ideal": v.mass(v.body["weight_ideal_kg"]),
    }


def weights_owned(prof, sysname):
    """Each item's exact weights or adjustable range, in the user's units, so a metric plan never says
    lb (M-27). It sits outside `training_profile`: a key inside would move `setup_id` on every accepted
    plan (N-11)."""
    labels = profile.equipment_labels()
    owned = ((prof or {}).get("equipment") or {}).items()
    rows = [(key, profile.weights_owned(item, sysname)) for key, item in owned]
    return [{"id": key, "label": labels.get(key, key), **row} for key, row in rows if row]


def _row(row, kind, value=""):
    return {"id": row["id"], "label": row["label"], "kind": kind, "value": value}


GAP_ROWS = (("fat_to_lose", "Fat to lose"), ("muscle_to_build", "Muscle to build"))
TREND_ROWS = (("waist", "Waist change"), ("weight", "Weight change"))


def gap_rows(g):
    """Fat to lose and muscle to build, unless they are zero."""
    return [
        {"id": key, "label": label, "kind": "gap", "value": g[key]}
        for key, label in GAP_ROWS
        if g and key in g and any(numbers(g[key]))
    ]


def _trend_rows(t):
    """The 4-week changes; `value` is the change as a plan would quote it, without its sign."""
    return [
        {"id": f"trend_{key}", "label": label, "kind": "trend", "value": t[key].split(" over")[0].lstrip("+−")}
        for key, label in TREND_ROWS
        if t[key]
    ]


def to_account(b):
    """What plan-check proves the plan used (Q5, the principle, Q51): every unmet ideal, the gaps, the
    4-week changes, a lab outside its own range and an HRV under its own average. A site reads its
    `gap`, never its `status`, which calls a site between one and two allowable errors over "at"
    (N-10)."""
    out = [_row(s, "ideal") for s in b["sites"] if s["gap"] not in (None, AT_IDEAL)]
    out += [_row(r, "ideal") for r in b["daily_ideals"] if r["met"] is False]
    out += [_row(r, "ideal") for r in b["fitness"] if r["met"] is False]
    out += gap_rows(b["gaps"]) + _trend_rows(b["trends_4_weeks"])
    out += [_row(r, "lab") for r in b["labs"] if r["range_status"] in ("under", "over")]
    return out + [_row(r, "hrv") for r in b["daily_ideals"] if r["trend"] == daily.TREND_WORDS[-1]]


def training_days(prof):
    """{"training_days": ["Monday", …]} once Your setup names its days, else {}."""
    days = weekdays.saved(prof)
    return {"training_days": weekdays.names(days)} if days else {}


def build(v, plans=None):
    """The brief as a dict, brief_id included; None without a height. `plans`: the accepted plans it follows, oldest
    first, all of them unless given."""
    b = v.body
    if b["height_cm"] is None:
        return None
    plans = plan.accepted_plans(v.store) if plans is None else plans
    last = plans[-1] if plans else None
    prof = profile.load(v.store)
    site_rows = sites(v)
    # the agent reads top to bottom: the person's state first, the catalog last (5-review item 11)
    brief = {
        "format": FORMAT,
        "priority": priority(v),
        # why the plan holds the weight, or "" (round 25, round 29)
        "hold": hold(v),
        "stop_flags": stop_flags(v),
        # the doctor lines Vitruvian paints beside the plan: read to write around, never to repeat (D177)
        "health_notes": views_add.health_lines(v, iso=True),
        "height": units.height_text(b["height_cm"], v.sys),
        "sites": site_rows,
        "weight": weight_block(v),
        "body_fat": body_fat(v),
        "gaps": brief_gaps(v),
        "trends_4_weeks": trends_block(v),
        "nutrition": nutrition(v, prof),
        "body_measures": body_measures(v),
        "fitness": fitness(v),
        "labs": labs(v),
        "labs_not_measured": labs_not_measured(v),
        "wearables_30_days": wearables(v),
        # D164: every daily metric against its ideal, judged on the 30-day mean
        "daily_ideals": daily_ideals(v),
        "training_profile": profile.setup_part(prof),
        "weights_owned": weights_owned(prof, v.sys),
        # which days Your setup trains on, by name, only once set (round 70): with none the brief, and its id, are
        # exactly as before. Outside `training_profile`, as weights_owned is, so `setup_id` reads only what was saved
        **training_days(prof),
        "town": profile.town(prof),
        # the gym's name and town, for the plan skill's optional lookup (D158); "" at home
        "gym": profile.gym(prof),
        # the user's own "other" equipment line; exercises with it are id "other" (D159)
        "other_equipment": profile.other_text(prof),
        # this year's age from Your details' birth year; context only, the ideal never uses it (D160, D163)
        "age_years": details.age_years(v.store, v.today),
        "previous_plan": previous(last),
        "since_previous_plan": since_previous_plan(v, last),
    }
    brief["to_account"] = to_account(brief)
    brief |= {
        "exercises": exercises(prof, {s["id"] for s in site_rows if s.get("status") == "over"}),
        "body_parts": profile.body_parts(),
    }
    # one read for any agent (round 72): over the ceiling, the oldest earlier values go first, and it says so
    brief = brief_fit.fitted(brief, v.store.path, v.sys)
    brief["brief_id"] = brief_id(brief)
    return brief


def answered(v):
    """The current plan was written from this very brief: the one built now, but for that plan itself (the same
    record, setup, details and day). A request for it again is a second run for nothing (round 23)."""
    plans = plan.accepted_plans(v.store)
    if not plans or not plans[-1].get("brief_id"):
        return False
    then = build(v, plans[:-1])
    return then is not None and then["brief_id"] == plans[-1]["brief_id"]


def gates(v):
    """The doctor lines and the gate labs outside their range that plan-check holds a plan to, by id: a plan made before
    one appeared was never held to it (round 33, H4: "See your doctor soon." at 165/105 above a plan still ✓)."""
    lines = [n["id"] for n in views_add.health_lines(v) if n["id"] in plan.GATE_NOTES]
    labs = []
    for lab, directions in plan.GATE_LABS.items():
        entry = views_add.latest_lab(v.record, lab)
        if entry is not None and range_status(entry) in directions:
            labs.append(lab)
    return sorted(lines + labs)


def _gate_ids(b):
    """The same, as a brief on disk carries them."""
    lines = [n.get("id") for n in b.get("health_notes") or [] if n.get("id") in plan.GATE_NOTES]
    labs = [r.get("id") for r in b.get("labs") or [] if r.get("range_status") in plan.GATE_LABS.get(r.get("id"), ())]
    return sorted(str(i) for i in lines + labs)


def _kidney(b):
    return ((b.get("nutrition") or {}).get("protein_g_per_day") or {}).get("kidney")


def _stop_ids(b):
    return [f.get("id") for f in b.get("stop_flags") or []]


def moved(saved, fresh):
    """What decides a plan's safety and moved since the brief on disk was written, or was edited in
    it. A new day, a new weigh-in or a health note moves none of these: Vitruvian paints a note live
    (Q9, D177)."""
    if not isinstance(saved, dict) or "__error__" in saved or fresh is None:
        return []
    out = [] if brief_id(saved) == saved.get("brief_id") else ["an edit to the file"]
    if _stop_ids(saved) != _stop_ids(fresh):
        out.append("a stop flag")
    if _kidney(saved) != _kidney(fresh):
        out.append("the kidney cap")
    # a doctor line or a gate lab holds the doses: a rewrite is checked against the brief that has it (round 33, H4)
    if _gate_ids(saved) != _gate_ids(fresh):
        out.append("a health line")
    if saved.get("priority") != fresh["priority"]:
        out.append("the priority")
    if saved.get("training_profile") != fresh["training_profile"]:
        out.append("Your setup")
    # every figure plan-check holds a plan to, as the engine builds it from the record now: an agent that edited the
    # intake range and recomputed brief_id passed "About 800 kcal a day" with numbers ✓ (round 35, C1-11, C2-9;
    # R30-C1-14). A weigh-in between the brief and the check moves them too, and the agent rewrites: the safe way
    out += [name for key, name in HELD_TO if _as_json(saved.get(key)) != _as_json(fresh.get(key))]
    return out


# the brief's fields plan-check reads a plan against, and their names in its refusal
HELD_TO = (
    ("nutrition", "the food numbers"),
    ("hold", "the hold"),
    ("sites", "the sites"),
    ("exercises", "the exercises"),
    ("age_years", "your age"),
    ("weights_owned", "your weights"),
    ("gym", "your gym"),
)


def _as_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def keep(store, brief):
    store.write_bytes(FILE, brief_fit.text(brief).encode("utf-8"))


def write(v):
    brief = build(v)
    if brief is not None:
        keep(v.store, brief)
    return brief
