"""Numbers and dates as people and documents write them (§6.10 step 2)."""

import datetime as dt
import math
import re

PLAIN = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
COMMA_DECIMAL = re.compile(r"^[+-]?\d+,\d+$")
THOUSANDS = re.compile(r"^\d{1,3}(,\d{3})+(\.\d+)?$")
QUALIFIERS = ("<=", ">=", "≤", "≥", "<", ">")
ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
SLASH_DATE = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})$")
DATE_UNCLEAR = "Date unclear: check it was read right."
# a date that reads both ways is no misreading: the person says once which way the document writes it (round 35, G-1),
# in no more words than the reason before it, so the row's Fix stays inside a 630 px window
DAY_MONTH_UNCLEAR = "Day and month read both ways: say which above."
# "Nov 5 2026", "November 5, 2026", "5 Nov 2026", "05-Nov-2026": a month by name is never either way round
MONTHS = {
    m: i + 1
    for i, names in enumerate(
        (
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        )
    )
    for m in names
}
MONTH_FIRST = re.compile(r"^([A-Za-z]+)\.?[\s-]+(\d{1,2}),?[\s-]+(\d{4})$")
DAY_FIRST = re.compile(r"^(\d{1,2})[\s-]+([A-Za-z]+)\.?,?[\s-]+(\d{4})$")
ORDERS = ("mdy", "dmy")


def number(text, sysname):
    """(value, qualifier) or None. Plain decimals; a leading < or > is kept as a
    qualifier; comma decimals only in metric locales; US thousands commas."""
    if isinstance(text, bool) or text is None:
        return None
    if isinstance(text, (int, float)):
        # NaN and infinity are no reading (round 25, review #19)
        return (float(text), None) if math.isfinite(text) else None
    s = str(text).strip().replace("−", "-").replace(" ", "")
    qualifier = None
    for q in QUALIFIERS:
        if s.startswith(q):
            qualifier = {"≤": "<=", "≥": ">="}.get(q, q)
            s = s[len(q) :]
            break
    if PLAIN.match(s):
        return float(s), qualifier
    # a comma before exactly 3 digits may be thousands: "10,500 steps" is never 10.5 (M-96)
    if sysname == "metric" and COMMA_DECIMAL.match(s) and not THOUSANDS.match(s):
        return float(s.replace(",", ".")), qualifier
    if sysname == "us" and THOUSANDS.match(s):
        return float(s.replace(",", "")), qualifier
    return None


def _valid(y, m, d):
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def _named_month(s):
    """A date with its month by name, or None when it isn't one."""
    m = MONTH_FIRST.match(s)
    if m and m.group(1).lower() in MONTHS:
        return _valid(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))) or DATE_UNCLEAR
    m = DAY_FIRST.match(s)
    if m and m.group(2).lower() in MONTHS:
        return _valid(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))) or DATE_UNCLEAR
    return None


def either_way(text, today=None):
    """((month, day), (day, month)) readings of a slash date that is a real day both ways and two different days, or
    None: what the person is asked once for a document (round 35, G-1), and exactly the dates `date` holds as both ways.
    By `today` a reading in the future is no reading at all: a document can't be dated after the day it is read, and
    "Dec 1, 2026" was offered on Nov 20 (round 40, M2); two days still to come are no question either (round 50)."""
    m = SLASH_DATE.match(str(text or "").strip())
    if not m or len(m.group(3)) != 4:
        return None
    a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    mdy, dmy = _valid(y, a, b), _valid(y, b, a)
    if not (mdy and dmy) or mdy == dmy:
        return None
    if today is not None and (mdy > today or dmy > today):
        return None
    return mdy, dmy


def date(text, sysname, today, order=None, fallback=None):
    """(date, None) or (None, reason). ISO first, then a month by name; else a slash date as the one real day it can be
    by today, whatever Units says (14 is no month, so 10/14/2026 is Oct 14: round 50, R49b-5), or the order the
    document's own dates, its agent or the person said (`order`, "mdy" or "dmy", round 35, G-1; round 64). A date that
    is a real day both ways as two different days reads by `fallback`, the computer's or the units' order (round 64);
    with neither it is held, and its document asked (`either_way`). Held too: a two-digit year, a future date,
    anything else."""
    if text is None or str(text).strip() == "":
        return None, "No date: add it with Fix."
    s = str(text).strip()
    m = ISO_DATE.match(s)
    if m:
        d = _valid(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if d is None:
            return None, DATE_UNCLEAR
        return _not_future(d, today)
    named = _named_month(s)
    if named is not None:
        return (None, named) if isinstance(named, str) else _not_future(named, today)
    m = SLASH_DATE.match(s)
    if not m:
        return None, DATE_UNCLEAR
    a, b, year = int(m.group(1)), int(m.group(2)), m.group(3)
    if len(year) != 4:
        return None, "Two-digit year: check it was read right."
    y = int(year)
    if order in ORDERS:
        said = _valid(y, a, b) if order == "mdy" else _valid(y, b, a)
        return (None, DATE_UNCLEAR) if said is None else _not_future(said, today)
    real = [d for d in dict.fromkeys((_valid(y, a, b), _valid(y, b, a))) if d is not None]
    if not real:
        return None, DATE_UNCLEAR
    # no document is dated on a day still to come, so a reading after today is none (M2)
    past = [d for d in real if d <= today]
    if len(past) == 2 and fallback in ORDERS:
        return past[0] if fallback == "mdy" else past[1], None
    if len(past) == 2:
        return None, DAY_MONTH_UNCLEAR
    return _not_future(past[0] if past else real[0], today)


def _not_future(d, today):
    if d > today:
        return None, "Date in the future: check it was read right."
    return d, None


# ---- what people type at a check-in (D69) --------------------------------------

FRACTIONS = {
    "¼": 0.25,
    "½": 0.5,
    "¾": 0.75,
    "⅛": 0.125,
    "⅜": 0.375,
    "⅝": 0.625,
    "⅞": 0.875,
    "⅓": 1 / 3,
    "⅔": 2 / 3,
}
MIXED = re.compile(r"^(\d+)(?:\s+|-)(\d+)/(\d+)$")
SIMPLE_FRACTION = re.compile(r"^(\d+)/(\d+)$")
UNICODE_MIXED = re.compile(r"^(\d+)?\s*([" + "".join(FRACTIONS) + r"])$")


def _fraction(n, d):
    n, d = int(n), int(d)
    if d == 0 or n >= d:
        return None
    return n / d


def measurement(text, sysname):
    """A tape or weight reading as people read it: 35.75, 35 3/4, 35-3/4, 35¾, 3/4,
    comma decimals in metric locales. None when it is not one number."""
    if text is None or isinstance(text, bool):
        return None
    if isinstance(text, (int, float)):
        return float(text) if math.isfinite(text) else None
    s = str(text).strip()
    m = MIXED.match(s)
    if m:
        part = _fraction(m.group(2), m.group(3))
        return None if part is None else int(m.group(1)) + part
    m = SIMPLE_FRACTION.match(s)
    if m:
        return _fraction(m.group(1), m.group(2))
    m = UNICODE_MIXED.match(s)
    if m:
        return int(m.group(1) or 0) + FRACTIONS[m.group(2)]
    parsed = number(s, sysname)
    if parsed is None or parsed[1] is not None:
        return None
    return parsed[0]


QUOTES = {"′": "'", "’": "'", "‘": "'", "`": "'", "″": '"', "”": '"', "“": '"', "''": '"'}
FEET = r"(?:'|ft|feet|foot)"
INCHES = r'(?:"|in|inch|inches)'
NUM = r"\d+(?:[.,]\d+)?"
CM_ONLY = re.compile(rf"^({NUM})\s*cm$")
M_ONLY = re.compile(rf"^({NUM})\s*m$")
IN_ONLY = re.compile(rf"^({NUM})\s*{INCHES}$")
FT_IN = re.compile(rf"^(\d+)\s*{FEET}\s*(?:({NUM})\s*{INCHES}?)?$")
DECIMAL_FT = re.compile(rf"^(\d+[.,]\d+)\s*{FEET}$")
TWO_NUMBERS = re.compile(rf"^(\d+)\s+({NUM})$")
BARE = re.compile(rf"^({NUM})$")
CM_PER_IN = 2.54


def _num(s):
    return float(s.replace(",", "."))


def _normal(text):
    s = str(text or "").strip().lower()
    for a, b in QUOTES.items():
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s)


def _feet_inches(feet, inches):
    if inches >= 12:
        return {"status": "refused", "reason": f"{int(feet)}′{inches:g}″: inches must be under 12."}
    return {"status": "ok", "cm": (feet * 12 + inches) * CM_PER_IN}


def _ask_decimal(raw):
    """5.11 could be 5 ft 11 in or 5.11 ft: ask, never guess (D69)."""
    whole, frac = re.split(r"[.,]", raw)
    choices = []
    if int(frac) <= 11:
        choices.append({"label": f"{whole} ft {int(frac)} in", "feet": whole, "inches": str(int(frac))})
    choices.append({"label": f"{raw} ft", "feet": f"{raw} ft", "inches": ""})
    question = " or ".join(c["label"] for c in choices) + "?"
    return {"status": "ask", "reason": question, "choices": choices}


def height(feet_text, inches_text, sysname):
    """Height from the feet box and the inches box (US) or one box (metric):
    {"status": "ok", "cm": …} · {"status": "ask", "reason", "choices"} · {"status": "refused", "reason"}.
    The feet box also takes 5'11", 5' 11", 5 11, 5ft 11in, 71 in, 180 cm."""
    s, extra = _normal(feet_text), _normal(inches_text)
    if s == "" and extra == "":
        return {"status": "refused", "reason": "Enter your height."}
    if extra != "":
        return _with_inches_box(s, extra, sysname)
    return _one_box(s, sysname)


def _with_inches_box(s, extra, sysname):
    m = FT_IN.match(s) if s else None
    if s and not (m and m.group(2) is None) and not re.match(r"^\d+$", s):
        return {"status": "refused", "reason": "Type feet in the first box and inches in the second."}
    feet = int(m.group(1)) if m else int(s or 0)
    inches_text = re.sub(rf"\s*{INCHES}$", "", extra)
    inches = measurement(inches_text, sysname)
    if inches is None:
        return {"status": "refused", "reason": f'"{extra}" is not a number of inches.'}
    return _checked(_feet_inches(feet, inches))


def _one_box(s, sysname):
    for pattern, to_cm in ((CM_ONLY, 1), (M_ONLY, 100), (IN_ONLY, CM_PER_IN)):
        m = pattern.match(s)
        if m:
            return _checked({"status": "ok", "cm": _num(m.group(1)) * to_cm})
    m = FT_IN.match(s)
    if m:
        return _checked(_feet_inches(int(m.group(1)), _num(m.group(2)) if m.group(2) else 0.0))
    m = DECIMAL_FT.match(s)
    if m:
        return _checked({"status": "ok", "cm": _num(m.group(1)) * 12 * CM_PER_IN})
    m = TWO_NUMBERS.match(s)
    if m and sysname == "us":
        return _checked(_feet_inches(int(m.group(1)), _num(m.group(2))))
    m = BARE.match(s)
    if m and sysname != "us":
        return _checked({"status": "ok", "cm": _num(m.group(1))})
    if m and re.search(r"[.,]", s):
        return _ask_decimal(s)
    if m:
        return _checked(_feet_inches(int(s), 0.0)) if int(s) <= 8 else _unit_needed(s)
    return {"status": "refused", "reason": "Height unreadable: try 5′11″, 71 in or 180 cm."}


def _unit_needed(s):
    return {"status": "refused", "reason": f"Add a unit: {s} in or {s} cm."}


def _checked(result):
    if result["status"] == "ok" and result["cm"] <= 0:
        return {"status": "refused", "reason": "Height must be more than 0."}
    return result
