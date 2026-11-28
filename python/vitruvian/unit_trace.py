"""Unit-aware tracing (D165): a number the plan writes with a unit Vitruvian knows passes only when
the brief holds that same number with a unit of the same family ("55 bpm" never traces to the VO₂
max ideal of 55 mL/kg/min). A family is the spellings of one unit; lab units come from the
dictionary. Numbers without a unit keep plan-check's other rules."""

import functools
import re

from . import dictionary, units
from .units import round_half_up

# a family: one unit's spellings, the first its name
FAMILIES = (
    ("lb", "lbs", "pound", "pounds"),
    ("kg", "kilogram", "kilograms", "kilo", "kilos"),
    ("stone", "stones"),
    ("oz", "ounce", "ounces"),
    ("g/kg", "g per kg", "grams per kg"),
    ("g/lb", "g per lb", "grams per lb"),
    ("g", "gram", "grams"),
    ("mg",),
    ("IU",),
    ("kcal", "calories", "calorie", "cal"),
    ("cm",),
    ("km",),
    ("mile", "miles"),
    ("in", "inch", "inches"),
    ("%",),
    ("bpm",),
    ("mmHg", "mm Hg"),
    ("steps", "step"),
    ("h", "hr", "hrs", "hour", "hours"),
    ("min", "mins", "minute", "minutes"),
    ("mL/kg/min",),
    ("ms",),
)
# a unit may follow a hyphen or sit in parentheses ("80-lb", "40 (pounds)"), and a slash ends it only
# before a period: "300 g/day" is grams, "96 mg/dL" a unit of its own
PER = r"(?:day|d|week|wk|night|session|meal)"
# "122/77 mmHg" names two numbers; RANGE sees only the second
BP_PAIR = re.compile(r"(\d{2,3})/\d{2,3}\s*mm\s?Hg", re.IGNORECASE)
# "in" is a word too: never before "a", "the", "your"… ("in a row", "in the morning"), nor "2 in reserve" (round 28)
IN_WORD = r"(?!\s+(?:a|an|the|to|your|each|one|two|three|bed|between|place|reserve)\b)"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
RANGE = rf"({NUMBER})(?:\s*(?:–|-|to)\s*({NUMBER}))?"


def _key(unit):
    return unit.lower().replace("µ", "u").replace(" ", "")


@functools.cache
def families():
    """{spelling key: family name}: the fixed families, then every lab unit as one family with the
    window's spelling of it (D174), so a lab's number traces in either."""
    out = {}
    for fam in FAMILIES:
        for spelling in fam:
            out[_key(spelling)] = fam[0]
    for m in dictionary.metrics():
        if m["group"] != "labs":
            continue
        for unit in m["accept_units"]:
            family = _key(units.lab_unit(unit))
            out.setdefault(_key(unit), family)
            out.setdefault(family, family)
    return out


@functools.cache
def _pattern():
    spellings = {s for fam in FAMILIES for s in fam}
    lab_units = {u for m in dictionary.metrics() if m["group"] == "labs" for u in m["accept_units"]}
    spellings |= lab_units | {units.lab_unit(u) for u in lab_units}
    parts = []
    for s in sorted(spellings, key=len, reverse=True):
        body = re.escape(s).replace(r"\ ", r"\s?")
        parts.append(body + (IN_WORD if s == "in" else ""))
    # a unit ends where no letter or digit goes on, and no slash but a period's
    return re.compile(rf"{RANGE}[\s-]*\(?(?:{'|'.join(parts)})\)?(?![A-Za-z0-9])(?!/(?!{PER}\b))", re.IGNORECASE)


def _family(written):
    return families().get(_key(written))


def family_of(word):
    """The unit family a word names, or None."""
    return _family(word)


def found(text):
    """[(the whole match, family, [number tokens])] for every number with a known unit."""
    out = []
    for m in _pattern().finditer(text):
        unit = text[m.end(2) if m.group(2) else m.end(1) : m.end()].strip(" -()")
        out.append((m.group(0).strip(), _family(unit), [t for t in m.groups() if t]))
    return out + [(m.group(0), "mmHg", [m.group(1)]) for m in BP_PAIR.finditer(text)]


# the brief's numbers whose unit is the key, not the text (D165)
KEY_UNITS = {"weights_lb": "lb", "range_lb": "lb", "minutes_per_session": "min"}


def _is_amount(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def brief_units(x, out=None, skip=()):
    """{family: [values]}: every number with a known unit in the brief, from its texts and from the
    keys that name a unit (a setup's `weights_lb`, a daily ideal's `threshold`)."""
    out = {} if out is None else out
    if isinstance(x, dict):
        unit = x.get("unit") if isinstance(x.get("unit"), str) else None
        for k, v in x.items():
            if k in skip:
                continue
            fam = (
                _family(KEY_UNITS[k])
                if k in KEY_UNITS
                else (_family(unit) if unit and k in ("value", "low", "high") else None)
            )
            held = [n for n in (v if isinstance(v, list) else [v]) if _is_amount(n)] if fam else []
            if held:
                out.setdefault(fam, []).extend(float(n) for n in held)
            else:
                brief_units(v, out, skip)
    elif isinstance(x, list):
        for v in x:
            brief_units(v, out, skip)
    elif isinstance(x, str):
        for _, fam, tokens in found(x):
            out.setdefault(fam, []).extend(float(t.replace(",", "")) for t in tokens)
    return out


def traced(token, family, have):
    """The token, at the decimals it was written with, equals a brief number of its family."""
    text = token.replace(",", "")
    decimals = len(text.split(".")[1]) if "." in text else 0
    value = float(text)
    return any(abs(round_half_up(a, decimals) - value) < 1e-9 for a in have.get(family, ()))


def untraced(text, have):
    """Each number-with-a-unit in `text` whose number the brief lacks in that unit family."""
    return [whole for whole, fam, tokens in found(text) if not all(traced(t, fam, have) for t in tokens)]
