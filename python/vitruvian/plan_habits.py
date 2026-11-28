"""A habit adds something the days and Food don't already say, or there is none (D190). The check
catches clear repeats only: a habit whose every word the food line, or one exercise, already holds.
Whether a habit is worth the person's attention stays the agent's."""

import re

from . import dose
from .plan_text import exercises, plan_texts

WORD = re.compile(r"[a-z]+")
# words with no content of their own: articles, timing, and the units a dose already states
FILLER = {
    "a",
    "an",
    "the",
    "at",
    "on",
    "in",
    "of",
    "to",
    "for",
    "with",
    "and",
    "or",
    "your",
    "you",
    "each",
    "every",
    "all",
    "after",
    "before",
    "during",
    "then",
    "it",
    "is",
    "be",
    "do",
    "day",
    "daily",
    "time",
    "once",
    "per",
    "s",
    "min",
    "minute",
    "sec",
    "second",
    "rep",
    "set",
    "g",
    "kcal",
    "h",
    "hour",
}


def _stem(word):
    """ "rowing", "rower" and "row" are one word, and so are "meal" and "meals"."""
    for end in ("ing", "er"):
        if word.endswith(end) and len(word) > len(end) + 2:
            return word[: -len(end)]
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


def words(text):
    return {_stem(w) for w in WORD.findall(text.lower())} - FILLER


def _exercise_words(ex, catalog):
    """The exercise's name, its catalog name and a cardio's effort: the day's line shows "easy pace"."""
    entry = catalog.get(ex["id"]) if isinstance(ex.get("id"), str) else None
    name = ex.get("name") if isinstance(ex.get("name"), str) else ""
    effort = ex.get("effort") if isinstance(ex.get("effort"), str) else ""
    return words(f"{name} {(entry or {}).get('name') or ''} {effort}")


def check(plan, catalog):
    """A habit that says again what the food line or one exercise says (D190). Its session words go
    first: "after each lifting day" is when, and the days already say what."""
    habits = plan_texts(plan.get("habits")) if isinstance(plan.get("habits"), list) else []
    food = words(plan.get("food")) if isinstance(plan.get("food"), str) else set()
    days = [_exercise_words(ex, catalog) for ex in exercises(plan)]
    out = []
    for habit in habits:
        said = words(dose.TIED_TO_SESSION.sub(" ", habit))
        if not said:
            continue
        if said <= food:
            out.append(f'a habit repeats Food ("{habit}"): add what the food line doesn\'t say, or leave it out')
        elif any(said <= day for day in days):
            out.append(f'a habit repeats the days ("{habit}"): add what the sessions don\'t say, or leave it out')
    return out
