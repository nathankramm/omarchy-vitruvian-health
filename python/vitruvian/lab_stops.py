"""A lab in the range that defines a condition is a stop, as the condition typed in Your setup is (round 35, M2; D308
for the typed words). Preparticipation screening sends anyone with known kidney or metabolic disease to a doctor before
exercise (Riebe et al. 2015; Whitfield et al. 2017), so a result that meets the published definition stops the plan
the same way: an eGFR under 15 is kidney failure (KDIGO 2024, Table 2: G5 <15 "Kidney failure"; Levey et al. 2020:
"kidney failure, which is defined as GFR <15"), and an HbA1c of 6.5% or more is the diabetes criterion (ADA Standards
of Care 2024, Table 2.1; International Expert Committee 2009), and so is a fasting glucose of 126 mg/dL (7.0 mmol/L) or
more (ADA 2024, Table 2.1: "FPG ≥126 mg/dL (≥7.0 mmol/L)"; NCD-RisC, Lancet 2016: diabetes "defined as fasting plasma
glucose of 7.0 mmol/L or higher"). A hemoglobin under 8.0 g/dL is severe anemia for a man
(WHO 2024 Table 3, <80 g/L; GBD 2021 Anaemia Collaborators 2023): no source says to see a doctor before training, so
the stop is the safe direction, never a dose. Each lifts with a newer result outside its range, or a doctor's
clearance said beside the condition in Limits ("Diabetes, cleared by my doctor to train"). A waist kept over twice its
ideal for the height stops it too (round 37, R24-A6)."""

import re

from . import profile, symptoms, units
from .clock import day_of

KIDNEY_FAILURE_BELOW = 15.0
DIABETES_FROM = 6.5
# mg/dL, the dictionary's unit: 7.0 mmol/L (round 38, M10)
FASTING_DIABETES_FROM = 126.0
SEVERE_ANEMIA_BELOW = 8.0
SEE = "See your doctor before training."


# (metric, the condition's words in Limits a clearance may name, the line's condition, is it in range)
UNDER, OVER = ("<", "≤"), (">", "≥")


def _below(limit):
    """In range under `limit`: "<15" is under 15 too; ">7" is no reading under 8."""
    return lambda v, q: (v < limit or (q[:1] in UNDER and v <= limit)) and q[:1] not in OVER


def _from(limit):
    return lambda v, q: v >= limit and q[:1] not in UNDER


STOPS = (
    ("egfr", r"kidney|renal|ckd", "kidney failure", _below(KIDNEY_FAILURE_BELOW)),
    ("hba1c", r"diabet\w*|blood sugar|a1c|hba1c", "diabetes", _from(DIABETES_FROM)),
    ("glucose_fasting", r"diabet\w*|blood sugar|glucose", "diabetes", _from(FASTING_DIABETES_FROM)),
    ("hemoglobin", r"anemi\w*|anaemi\w*|hemoglobin|haemoglobin", "severe anemia", _below(SEVERE_ANEMIA_BELOW)),
)
LABELS = {"egfr": "eGFR", "hba1c": "HbA1c", "glucose_fasting": "Fasting glucose", "hemoglobin": "Hemoglobin"}


def _cleared(limits, words):
    """Limits says a doctor cleared the person for this condition, in the condition's own sentence."""
    for m in re.finditer(rf"\b(?:{words})\b", limits, re.IGNORECASE):
        if symptoms.cleared_at(limits, m.start()):
            return True
    return False


def lines(v, iso=False):
    """[(id, line)]: each lab stop in force, the latest result's own words and date, then the doctor line."""
    from . import views_add

    limits = profile.limits_text(profile.load(v.store))
    out = []
    for mid, words, condition, in_range in STOPS:
        last = views_add.latest_lab(v.record, mid)
        if last is None or not isinstance(last.get("value"), (int, float)):
            continue
        if not in_range(float(last["value"]), last.get("qualifier") or "") or _cleared(limits, words):
            continue
        day = day_of(last["date"])
        when = day.isoformat() if iso else units.date_text(day, v.sys, v.today)
        shown = views_add.written(last)
        said = units.with_unit(views_add.as_written(last, shown), str(shown.get("unit") or last["unit"]))
        out.append((mid, f"{LABELS[mid]} {said} on {when} is in the range that defines {condition}. {SEE}"))
    return out


def lab_stop(v, iso=False):
    """The lab stops as one line, or None."""
    said = [line for _, line in lines(v, iso)]
    return " ".join(said) if said else None


# a clearance beside the waist's own words lifts its stop, as one beside a condition does (D324)
WAIST_WORDS = r"waist|weight|obes\w*|bmi"


def waist_stop(v, iso=False):
    """The latest waist, kept over twice its ideal for the height (the check-in's own line, round 37, R24-A6): no
    sourced bound says what a plan should do there, so the safe direction is the doctor line, until a waist under it or
    a clinician's clearance in Limits. None otherwise."""
    from . import ideal

    last = v.record.current("waist")
    height = v.body["height_cm"]
    if last is None or height is None:
        return None
    if last["value"] <= units.bounds("waist", ideal.ideal(height)["sites"]["waist"])[1]:
        return None
    if _cleared(profile.limits_text(profile.load(v.store)), WAIST_WORDS):
        return None
    day = day_of(last["date"])
    when = day.isoformat() if iso else units.date_text(day, v.sys, v.today)
    said = units.value_text("waist", last["value"], v.sys)
    return f"Waist {said} on {when} is more than twice the ideal for your height. {SEE}"


def stop(v, iso=False):
    """Every stop from the record as one line, the labs' then the waist's, or None."""
    said = [t for t in (lab_stop(v, iso), waist_stop(v, iso)) if t]
    return " ".join(said) if said else None
