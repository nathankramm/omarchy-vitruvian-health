"""The plan's text, for the rules that read it: every line the user sees, by sentence and by number.
A field of the wrong type is left out here and refused by its own check (D175)."""

import re

from .units import MONTHS

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
ISO_DAY = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# no dates a plan may quote: old by definition, evidence, or the brief's own stamp
NOT_DATED_KEYS = {"generated_at", "saved_at", "previous_plan", "history", "note", "basis", "citations"}
NO_DATES = re.compile(r"(?!)")
# a sentence ends at ".", "!", "?" or ";" before a space, never at a decimal point
SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n")


def plan_texts(*values):
    """The strings among values or lists of values."""
    out = []
    for value in values:
        out += [t for t in (value if isinstance(value, list) else [value]) if isinstance(t, str)]
    return out


def exercises(plan):
    sessions = plan.get("sessions")
    for s in sessions if isinstance(sessions, list) else []:
        for ex in s.get("exercises") if isinstance(s, dict) and isinstance(s.get("exercises"), list) else []:
            if isinstance(ex, dict):
                yield ex


def all_text(plan):
    """[(where, text)]: every line of the plan the user reads."""
    sessions = plan.get("sessions")
    names = [s.get("name") for s in sessions if isinstance(s, dict)] if isinstance(sessions, list) else []
    out = [("the summary", plan.get("summary")), ("food", plan.get("food")), ("the suggestion", plan.get("suggestion"))]
    out += [("a habit", h) for h in plan_texts(plan.get("habits"))]
    out += [("a session name", n) for n in names]
    for ex in exercises(plan):
        out += [
            (f'exercise "{ex.get("name")}"', ex.get(k)) for k in ("name", "load", "workaround", "cue", "bad_weather")
        ]
    return [(where, text) for where, text in out if isinstance(text, str) and text]


def progression_texts(plan):
    """The progression lines: one per kind (D190), or a format-7 plan's one line."""
    raw = plan.get("progression")
    lines = raw.values() if isinstance(raw, dict) else [raw]
    return [line for line in lines if isinstance(line, str) and line]


def word_text(plan):
    """all_text and the progression lines: every line the user reads, for a rule on words, food, calories, protein
    and age. A step's size in progression is a dose (Q4), so only the bare-number rule stays on all_text, and the
    number trace reads progression for every unit that is no step's size (round 28, review #4)."""
    return all_text(plan) + [("progression", line) for line in progression_texts(plan)]


def sentences(text):
    return [s for s in SENTENCE.split(text) if s.strip()]


def numbers(*values):
    """Every number written in these texts, as floats: "16.2%" and "16.2 %" are one number."""
    out = set()
    for text in plan_texts(*values):
        out |= {float(t.replace(",", "")) for t in NUMBER.findall(text)}
    return out


def _days(x, out):
    """Every ISO day the brief carries, by key or in a sentence ("37.2 in on 2026-10-07")."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in NOT_DATED_KEYS:
                _days(v, out)
    elif isinstance(x, list):
        for v in x:
            _days(v, out)
    elif isinstance(x, str):
        out.update(ISO_DAY.findall(x))
    return out


def _forms(year, month, day):
    """A day as a plan writes it, with the year first so "Oct 18, 2026" is cut whole."""
    if not 1 <= int(month) <= 12:
        return []
    short = f"{MONTHS[int(month) - 1]} {int(day)}"
    return [f"{year}-{month}-{day}", f"{short}, {year}", short]


def date_pattern(brief):
    """The brief's own dates as a plan writes them: such a date is a date, not an index number. Only
    these: "Oct 30" stays a number unless the record holds that day (F04, F12)."""
    forms = sorted({f for d in _days(brief, set()) for f in _forms(*d)}, key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(map(re.escape, forms)) + r")\b", re.I) if forms else NO_DATES


def number_values(value):
    """Every number in a JSON value of the brief, written in text or held as a number."""
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {float(value)}
    if isinstance(value, str):
        return numbers(value)
    parts = value.values() if isinstance(value, dict) else value
    return set().union(*(number_values(v) for v in parts)) if parts else set()
