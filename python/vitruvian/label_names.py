"""A row's own label against the metric it is sent as (round 44, F6): "HDL CHOLESTEROL" sent as LDL-C, "Hip
circumference" as the waist, "Diastolic" as systolic and "Goal weight" as a weight were saved at once, and the record
keeps no label to see it by later. A label that names another of the dictionary's metrics, a test Vitruvian doesn't
track, or a goal, a ratio or another measure of the same thing sends its row to Review. A label that names nothing
known stays as it was: this reads what a label says, never what it leaves out."""

import functools
import re

from . import dictionary

# what a label calls a metric beyond its dictionary names
SYNONYMS = {
    "weight": ["bodyweight", "body wt", "wt"],
    "waist": ["abdominal circumference", "waist girth", "abdominal girth"],
    "hips": ["hip", "hip girth", "seat"],
    "chest": ["bust", "chest girth"],
    "biceps_flexed": ["upper arm", "arm circumference", "bicep"],
    "resting_hr": ["rhr", "resting pulse"],
    "bp_systolic": ["sbp", "systolic bp", "sys"],
    "bp_diastolic": ["dbp", "diastolic bp", "dia"],
    "glucose_fasting": ["glucose", "blood sugar", "fasting blood sugar"],
    "hs_crp": ["crp", "c-reactive protein"],
    "vitamin_d_25oh": ["vit d", "vitamin d3"],
    "hemoglobin": ["haemoglobin"],
    "hrv_sdnn": ["hrv"],
}
# metrics a label may name alike: one name for two units, or one for two ways of measuring
FAMILIES = ({"lpa_mass", "lpa_molar"}, {"hrv_sdnn", "hrv_rmssd"})
# a name that only says the kind: "Cholesterol, HDL" names HDL first
GENERIC = {"cholesterol", "chol", "heart rate", "testosterone", "glucose", "pulse"}
# tests and measures on a lab report or a scan that no metric is: a row sent as a metric whose label names one of these
# is another value
UNTRACKED = [
    "creatinine", "bun", "urea", "ast", "sgot", "alp", "alkaline phosphatase", "ggt", "bilirubin", "albumin",
    "protein, total", "total protein", "sodium", "potassium", "chloride", "calcium", "magnesium", "phosphorus", "co2",
    "carbon dioxide", "wbc", "rbc", "white blood cell", "red blood cell", "hematocrit", "haematocrit", "hct",
    "platelets", "platelet", "mcv", "mch", "mchc", "rdw", "t3", "t4", "free t4", "free t3", "psa", "insulin",
    "uric acid", "iron", "tibc", "transferrin", "b12", "folate", "cortisol", "estradiol", "shbg", "lh", "fsh",
    "prolactin", "dhea", "igf-1", "vldl", "ldl particle", "ldl-p", "bmi", "body mass index", "visceral fat",
    "fat mass", "bone density", "bmd", "body water", "max heart rate", "maximum heart rate", "peak heart rate",
    "heart rate recovery", "respiratory rate", "spo2", "oxygen saturation", "temperature",
]  # fmt: skip
# words beside a metric's own name that make it another value: a goal, a share of another, a peak, an unbound part
OTHER_MEASURE = re.compile(
    r"(?<![a-z0-9])(?:goal|target|ideal|desired|predicted|recommended|optimal|ratio|free|bioavailable|max|maximum"
    r"|peak|change|difference|delta|percentile|z-score|t-score)(?![a-z0-9])"
)
UNTRACKED_KEY = "_untracked"
# a label that names someone else: a visit note's family history is another person's value (round 62, R62-4: "father's
# LDL was 190 mg/dL" was saved as the person's own)
ANOTHER_PERSON = re.compile(
    r"(?<![a-z0-9])(?:(?:grand|great-grand|step-?)?(?:father|mother|parents?|sons?|daughters?|child|children)"
    r"|(?:step-?|half-)?(?:brother|sister)|siblings?|spouse|wife|husband|partner|family|mom|dad|aunt|uncle|cousin"
    r"|maternal|paternal)"
    r"(?:'s|s')?(?![a-z0-9])"
)


@functools.cache
def _phrases():
    """[(phrase, metric id or UNTRACKED_KEY)], the longest first."""
    pairs = []
    for entry in dictionary.metrics():
        mid = entry["id"]
        names = [entry.get("label") or "", *(entry.get("aliases") or []), *SYNONYMS.get(mid, [])]
        pairs += [(n.lower(), mid) for n in names if n]
    pairs += [(n, UNTRACKED_KEY) for n in UNTRACKED]
    return sorted(set(pairs), key=lambda pair: (-len(pair[0]), pair))


def _pattern(phrase):
    return re.compile(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])")


def named(label):
    """({metric id or UNTRACKED_KEY: [phrases]}, what is left of the label once they are taken out)."""
    left = str(label or "").lower().replace("’", "'")
    found = {}
    for phrase, key in _phrases():
        pattern = _pattern(phrase)
        if not pattern.search(left):
            continue
        found.setdefault(key, []).append(phrase)
        left = pattern.sub(" ", left)
    return found, left


def _family(metric):
    return next((f for f in FAMILIES if metric in f), {metric})


def _said(mid):
    """A metric's label as a sentence says it: "weight", "HDL-C", "Lp(a)"."""
    label = dictionary.get(mid)["label"] if mid != UNTRACKED_KEY else "a test Vitruvian doesn't track"
    if mid == UNTRACKED_KEY or any(c.isupper() for c in label[1:]) or "(" in label:
        return label
    return label[0].lower() + label[1:]


def another_person(label):
    """The word in a label that names someone else ("father's"), or ""."""
    found = ANOTHER_PERSON.search(str(label or "").lower().replace("’", "'"))
    return found.group(0) if found else ""


def contradiction(label, metric):
    """Why this label isn't the metric's, in Vitruvian's own names (never the document's words), or ""."""
    found, left = named(label)
    own = _family(metric)
    others = [k for k in found if k not in own]
    mine = [p for k in found if k in own for p in found[k]]
    specific = [k for k in others if not set(found[k]) <= GENERIC]
    if others and (not mine or (set(mine) <= GENERIC and specific)):
        return f"This row is {_said(metric)}, but its label names {_said((specific or others)[0])}"
    if found and OTHER_MEASURE.search(left):
        return f"This row is {_said(metric)}, but its label names a goal, a ratio or another measure"
    return ""
