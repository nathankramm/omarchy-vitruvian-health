"""Unit systems, conversions to canonical, and every number and date shown (§5.2, §6.13)."""

import datetime as dt
import math
import re

from . import dictionary

US_TERRITORIES = ("US", "LR", "MM")
KG_PER_LB = 0.45359237
CM_PER_IN = 2.54
# a rounding apart is one height: 188 cm from a phone is 6′2″ on the tape, and rewrites nothing
SAME_HEIGHT_CM = 0.5
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class UnitError(ValueError):
    pass


# ---- the system -----------------------------------------------------------


def territory(env):
    for key in ("LC_ALL", "LC_MEASUREMENT", "LANG"):
        value = env.get(key) or ""
        if value:
            base = value.split(".")[0].split("@")[0]
            return base.split("_")[1].upper() if "_" in base else ""
    return ""


def system(env, setting="auto"):
    """us | metric. The widget setting wins over the locale's territory."""
    if setting in ("us", "metric"):
        return setting
    return "us" if territory(env) in US_TERRITORIES else "metric"


# ---- conversions ----------------------------------------------------------


def normalize_unit(unit):
    """Case, spaces and the micro sign only; never a guess (D10)."""
    if unit is None:
        return None
    u = str(unit).strip().lower().replace(" ", "")
    u = u.replace("µ", "u").replace("μ", "u").replace("·", ".").replace("*", ".")
    return u or None


def hba1c_ifcc_to_ngsp(mmol_per_mol):
    return 0.09148 * mmol_per_mol + 2.152


def hba1c_ngsp_to_ifcc(percent):
    return (percent - 2.152) / 0.09148


FORMULAS = {"hba1c_ifcc_to_ngsp": (hba1c_ifcc_to_ngsp, hba1c_ngsp_to_ifcc)}


# a lab's mark that its value was calculated, after the unit: Quest prints "mg/dL (calc)" for LDL-C (round 35, G-5)
CALCULATED = re.compile(r"\s*\((?:calc|calculated)\)\s*$", re.IGNORECASE)


def accepted(metric_id, unit):
    """The factor or formula for a unit, or None when the metric does not accept it. "(calc)" after a unit says how
    the lab got the value, never what unit it is in."""
    m = dictionary.get(metric_id)
    want = normalize_unit(None if unit is None else CALCULATED.sub("", str(unit)))
    if m is None or want is None:
        return None
    for name, rule in m["accept_units"].items():
        if normalize_unit(name) == want:
            return rule
    return None


def to_canonical(metric_id, value, unit):
    rule = accepted(metric_id, unit)
    if rule is None:
        raise UnitError(f"{unit!r} is not a unit for {metric_id}")
    if isinstance(rule, dict):
        return FORMULAS[rule["formula"]][0](value)
    return value * rule


def from_canonical(metric_id, value, unit):
    rule = accepted(metric_id, unit)
    if rule is None:
        raise UnitError(f"{unit!r} is not a unit for {metric_id}")
    if isinstance(rule, dict):
        return FORMULAS[rule["formula"]][1](value)
    return value / rule


def bounds(metric_id, ideal_cm=None):
    """(low, high) in canonical units; tape sites need the ideal at the user's height."""
    b = dictionary.get(metric_id)["bounds"]
    if isinstance(b, dict):
        if ideal_cm is None:
            return None
        lo, hi = b["ideal_multiple"]
        return (lo * ideal_cm, hi * ideal_cm)
    return (b[0], b[1])


# ---- numbers --------------------------------------------------------------


def round_half_up(x, decimals=0):
    q = 10**decimals
    return math.floor(x * q + 0.5) / q


def num(x, decimals=0):
    """'8,000' or '12.8'; a negative zero prints as 0."""
    r = round_half_up(x, decimals)
    if r == 0:
        r = 0.0
    return f"{r:,.{decimals}f}"


# one display spelling per unit (D174), by normalize_unit's key; the record keeps what was written
LAB_UNITS = {
    "iu/l": "U/L",
    "u/l": "U/L",
    "uiu/ml": "\u00b5IU/mL",
    # TSH's own unit, as the dictionary and a report spell it: "2.10 mIU/L" showed as uIU/mL, the same number in a unit
    # the paper never printed (round 38, G-10)
    "miu/l": "mIU/L",
    "ug/l": "\u00b5g/L",
    "ug/dl": "\u00b5g/dL",
    "umol/l": "\u00b5mol/L",
    "ml/min/1.73m2": "mL/min/1.73 m\u00b2",
    "ml/min/1.73m\u00b2": "mL/min/1.73 m\u00b2",
    "%oftotalhgb": "%",
}
RANGE_DASH = re.compile(r"(?<=\d)\s*-\s*(?=\d)")
RANGE_SIGN = re.compile(r"^\s*(<=|>=|\u2264|\u2265|<|>)\s*")
RANGE_SIGNS = {"<=": "\u2264", ">=": "\u2265"}


def lab_unit(unit):
    """A unit in its one display spelling: display only, the numbers never change (D174)."""
    return LAB_UNITS.get(normalize_unit(unit), unit)


def with_unit(number, unit):
    """ "13.5%", "92 mg/dL": a percent touches its number; no unit, the number alone."""
    shown = lab_unit(unit) if unit else ""
    if not shown:
        return str(number)
    return f"{number}{shown}" if shown == "%" else f"{number} {shown}"


# a lab's printed range is data: numbers, comparators, a dash, the decimal mark and the metric's own units, so a
# document's words never ride into the brief as the lab's (round 25, review #6)
RANGE_CHARS = re.compile(r"^[\d\s.,<>=≤≥\-–—‒−]*$")
MAX_RANGE = 32


# Quest prints "at or over 40" as "> OR = 40": the same range as "≥ 40", kept in that form (round 35, G-5: it was stored
# as no range at all, and Health showed HDL-C with its range blank)
OR_EQUAL = re.compile(r"([<>])\s*OR\s*=\s*", re.IGNORECASE)


def lab_range(metric, text):
    """The range as written when it is only a range, else ""."""
    if not isinstance(text, str) or not text.strip() or len(text.strip()) > MAX_RANGE:
        return ""
    text = OR_EQUAL.sub(lambda m: ("≥" if m.group(1) == ">" else "≤") + " ", text)
    rest = text.strip()
    for spelling in sorted((dictionary.get(metric) or {}).get("accept_units") or {}, key=len, reverse=True):
        rest = re.sub(re.escape(spelling), " ", rest, flags=re.IGNORECASE)
    return text.strip() if RANGE_CHARS.match(rest) and re.search(r"\d", rest) else ""


def range_text(text):
    """A lab's range with an en dash and a spaced comparator: "100–199", "> 39". Typography only."""
    if not text:
        return ""
    signed = RANGE_SIGN.sub(lambda m: RANGE_SIGNS.get(m.group(1), m.group(1)) + " ", str(text))
    return RANGE_DASH.sub("\u2013", signed)


# a number keeps its unit where a line can wrap: "60" at a line's end and "min" on the next reads
# wrong (D183). Time and dose words count, "4 days a week" and "6–8 reps"; a box's own text doesn't
UNIT_WORDS = (
    *("lb", "lbs", "kg", "g", "mg", "oz", "st", "stone", "kcal", "in", "cm", "mm", "m", "m²", "km", "mi", "miles"),
    *("ng", "pg", "U", "IU", "mIU", "mmol", "nmol", "µmol", "pmol", "mL", "L", "dL", "bpm", "mmHg", "ms", "s", "sec"),
    *("min", "mins", "minute", "minutes", "h", "hr", "hrs", "hour", "hours", "day", "days", "week", "weeks"),
    *("month", "months", "year", "years", "rep", "reps", "set", "sets", "steps"),
)
UNIT_AFTER_NUMBER = re.compile(r"(?<=\d) (?=(?:" + "|".join(sorted(UNIT_WORDS, key=len, reverse=True)) + r")(?!\w))")
NBSP = "\u00a0"
# and a range keeps both ends: a line may break after an en dash, so "2,750–" could end one and "3,350" start
# the next (D185). A word joiner has no width and says no break here
RANGE_DASH_BETWEEN_NUMBERS = re.compile(r"(?<=\d)\u2013(?=\d)")
WORD_JOINER = "\u2060"
# what a form's box holds goes back to the engine as typed
TYPED_KEYS = ("values",)


# a date its day and year, and the word that leads it in: the hover's narrow column broke "on Dec 10" as "on Dec" over
# "10" (round 65, D517)
DATE_LED = re.compile(rf"(?<!\S)((?:on|from|since|due) )?({'|'.join(MONTHS)}) (\d{{1,2}})(, \d{{4}})?(?!\d)")


def date_kept(text):
    """ "estimate from your waist on Dec 10" with "on Dec 10" one piece a line never breaks."""

    def joined(m):
        lead = (m.group(1) or "").replace(" ", NBSP)
        return f"{lead}{m.group(2)}{NBSP}{m.group(3)}{(m.group(4) or '').replace(' ', NBSP)}"

    return DATE_LED.sub(joined, text)


def keep_together(value):
    """Every text under `value` with each number joined to its unit and each range's ends joined, for the
    card and the plan's page."""
    if isinstance(value, str):
        return RANGE_DASH_BETWEEN_NUMBERS.sub("\u2013" + WORD_JOINER, UNIT_AFTER_NUMBER.sub(NBSP, value))
    if isinstance(value, list):
        return [keep_together(v) for v in value]
    if isinstance(value, dict):
        return {k: v if k in TYPED_KEYS else keep_together(v) for k, v in value.items()}
    return value


def trimmed(x):
    """A number with no forced decimals: "9,000", "0.5", "1.75"."""
    return f"{round_half_up(x, 2):,.2f}".rstrip("0").rstrip(".")


def value_parts(metric_id, canonical, sysname):
    """(number text, unit text) in the display units of the system."""
    d = dictionary.get(metric_id)["display"][sysname]
    unit, decimals = d["unit"], d["decimals"]
    if unit == "ft_in":
        return feet_inches(canonical / CM_PER_IN), ""
    if unit == "h_min":
        return hours_minutes(canonical), ""
    if unit == "count" or unit == "score":
        return num(canonical, 0), ""
    shown = from_canonical(metric_id, canonical, unit)
    return num(shown, decimals), lab_unit(unit)


def value_text(metric_id, canonical, sysname):
    number, unit = value_parts(metric_id, canonical, sysname)
    return with_unit(number, unit)


def length_text(cm, sysname, decimals=1):
    if sysname == "us":
        return f"{num(cm / CM_PER_IN, decimals)} in"
    return f"{num(cm, decimals)} cm"


def shown_gap_cm(you_cm, ideal_cm, sysname, decimals=1):
    """A gap as the two lengths shown beside it subtract: 36.3 in less 31.6 in is 4.7 in, never the 4.8 the unrounded
    values give (round 40, G-9). The gap itself, and every rule on it, stays the unrounded one."""
    scale = CM_PER_IN if sysname == "us" else 1.0
    return (round_half_up(you_cm / scale, decimals) - round_half_up(ideal_cm / scale, decimals)) * scale


def mass_text(kg, sysname, decimals=1):
    if sysname == "us":
        return f"{num(kg / KG_PER_LB, decimals)} lb"
    return f"{num(kg, decimals)} kg"


def mass_unit(sysname):
    return "lb" if sysname == "us" else "kg"


def length_unit(sysname):
    return "in" if sysname == "us" else "cm"


def feet_inches(inches):
    whole = round_half_up(inches, 1)
    feet = int(whole // 12)
    rest = round_half_up(whole - feet * 12, 1)
    rest_text = f"{int(rest)}" if rest == int(rest) else f"{rest:.1f}"
    return f"{feet}′{rest_text}″"


def height_text(cm, sysname):
    if sysname == "us":
        return feet_inches(cm / CM_PER_IN)
    return f"{num(cm, 0)} cm"


def hours_minutes(minutes):
    total = int(round_half_up(minutes, 0))
    h, m = divmod(total, 60)
    if h == 0:
        return f"{m} min"
    return f"{h} h {m:02d} min"


# ---- dates ----------------------------------------------------------------


def date_text(day, sysname, today=None):
    """'Oct 30' this year, 'Oct 30, 2025' otherwise, for every unit system (D174): the product is
    in US English; `sysname` stays so a caller never has to know that."""
    if isinstance(day, str):
        day = dt.date.fromisoformat(day[:10])
    month = MONTHS[day.month - 1]
    same_year = today is not None and today.year == day.year
    return f"{month} {day.day}" if same_year else f"{month} {day.day}, {day.year}"
