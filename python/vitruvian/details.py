"""Your details (D163): the height and the birth year. Onboarding asks both; the "Your details" view
edits them. The height is a record entry (a change is a new entry, never an overwrite); the birth
year is details.json. A birth year saved in Your setup before D163 is read from there until the
next save moves it."""

from . import checkin, units
from .clock import iso

FILE = "details.json"
FORMAT = 1
FIRST_BIRTH_YEAR = 1900
# built for adults, open from 16 (round 25); at 16 and 17 a plan holds no cut and names no calorie figure
MIN_AGE = 16
ADULT_AGE = 18
TOO_YOUNG = "Vitruvian is for ages 16 and up."
SOURCE = "details"
SAME_CM = 0.01
RECALC_LINE = "Every ideal will be recalculated for your new height."


def _year_of(raw):
    year = raw.get("birth_year") if isinstance(raw, dict) and "__error__" not in raw else None
    return year if isinstance(year, int) and not isinstance(year, bool) else None


def birth_year(store):
    """The saved year; else one an older Your setup kept (D162); else None."""
    return _year_of(store.read_json(FILE)) or _year_of(store.read_json("training-profile.json"))


def age_years(store, today):
    """The youngest the birth year allows today, as both age gates count it, for the brief's context; None without one
    (D160). This year less the birth year was one too high until the birthday: a 17-year-old's brief said 18 beside
    "growing" (round 33, A-8)."""
    return _youngest(store, today)


def youngest_age(year, today):
    """The youngest a person born in `year` can be today: until Dec 31 one born on Dec 31 hasn't had this year's
    birthday. Both age gates count it, since only the year is known (round 28, review #8: a 17-year-old born in
    December 2008 counted as 18 all year)."""
    return today.year - year - (0 if (today.month, today.day) == (12, 31) else 1)


def _youngest(store, today):
    year = birth_year(store)
    return youngest_age(year, today) if year else None


def parse_year(x, today):
    """(year, reason): a year as typed ("1988") or a number; required, never a full date (D162)."""
    # isdecimal: "²" is a digit to isdigit, and int() can't read it (M-117)
    if isinstance(x, str) and x.strip().isdecimal():
        x = int(x.strip())
    if not isinstance(x, int) or isinstance(x, bool) or not FIRST_BIRTH_YEAR <= x <= today.year:
        return None, f"Enter a birth year from {FIRST_BIRTH_YEAR} to {today.year}."
    if youngest_age(x, today) < MIN_AGE:
        return None, TOO_YOUNG
    return x, None


def too_young(store, today):
    age = _youngest(store, today)
    return age is not None and age < MIN_AGE


def growing(store, today):
    """16 or 17 at the youngest the birth year allows: still growing, so a plan holds no cut (round 25, 28)."""
    age = _youngest(store, today)
    return age is not None and MIN_AGE <= age < ADULT_AGE


def save_year(store, year, now):
    store.write_json(FILE, {"format": FORMAT, "birth_year": year, "saved_at": iso(now)})


def migrate(store, now):
    """Moves a birth year an older Your setup kept into details.json, once (D163)."""
    if _year_of(store.read_json(FILE)) is None:
        legacy = _year_of(store.read_json("training-profile.json"))
        if legacy is not None:
            save_year(store, legacy, now)


def height_entry(spec, record, sysname, today, now):
    """(entries, refusal): a new height entry when it differs from the current one, [] when the
    same; refusal is the engine's result for an unreadable or ambiguous height."""
    payload = {"values": {"height": spec}, "confirm": [checkin.confirmation("height", spec, today)]}
    evaluation, error = checkin.evaluate(payload, record, sysname, today)
    if error:
        return None, {"status": "refused", "reason": error}
    res = evaluation["results"]["height"]
    if res["status"] != "ok":
        return None, {k: res[k] for k in ("status", "reason", "choices") if k in res}
    current = record.current("height")
    if current is not None and abs(current["value"] - res["value"]) < SAME_CM:
        return [], None
    return checkin.entries_for(evaluation, SOURCE, now), None


def _height_values(cm, sysname):
    """The boxes' starting text: feet and inches, or cm, as onboarding takes them."""
    if cm is None:
        return {"feet": "", "inches": "", "cm": ""}
    inches = units.round_half_up(cm / units.CM_PER_IN, 1)
    feet = int(inches // 12)
    rest = units.round_half_up(inches - feet * 12, 1)
    return {
        "feet": str(feet),
        "inches": f"{rest:g}",
        "cm": units.num(cm, 0),
    }


def form(v):
    """What Your details paints: the labels, the saved values and the year's bounds."""
    height = v.record.current("height")
    year = birth_year(v.store)
    return {
        "title": "Your details",
        # a record without a birth year opens Your details on Make a plan, the year focused
        "focus": "" if year is not None else "birth_year",
        "year_min": FIRST_BIRTH_YEAR,
        "year_max": v.today.year,
        "recalc": RECALC_LINE,
        "labels": {
            "height": "Height",
            "birth_year": "Birth year",
            "birth_year_hint": "e.g. 1988",
            # onboarding's words, so the same fact reads one way (round 18)
            "birth_year_why": "Plans use your age; no ideal does.",
            "save": "Save",
            "cancel": "Cancel",
            # what a dim Save waits for (D187)
            "year_waits": f"Save waits for a year from {FIRST_BIRTH_YEAR} to {v.today.year}.",
        },
        "values": {
            **_height_values(height["value"] if height else None, v.sys),
            "birth_year": str(year or ""),
        },
    }
