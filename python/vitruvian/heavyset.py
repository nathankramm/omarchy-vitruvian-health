"""Copy for HeavySet (round 80): the shown plan's training days as HeavySet routines, one a training day, in the plain
text HeavySet imports, built here and sent nowhere. Its help page's syntax: "## Name", a "/Folder/Path" line, then
"A. Overhead Press, 3 sets, 8-12 reps, 3:30 rest"; and the rules HeavySet's developer gave in writing on 2026-12-21, so
every version reads it alike. Only lifts go: a routine holds sets, reps, RPE and rest, no timed work and no note."""

import datetime as dt
import json
import os
import re
import unicodedata

from . import dose, profile
from .dictionary import PLUGIN_ROOT

TABLE_PATH = os.path.join(PLUGIN_ROOT, "data", "heavyset.json")
# every plan's routines go in a folder of its own at the top of Routines, so a changed plan never mixes with an older
# one. One level deep: HeavySet puts a code's folder inside the one picked and never joins two of a name, so a folder
# for all plans came in a second time with each new plan (the owner's iPhone, 2026-12-23)
FOLDER = "Vitruvian Plan"
ROUTINE = "Vitruvian"
# what HeavySet reads as a parameter wherever it stands in a part with a number: "2 warm-up sets" sets 2 sets and adds
# a 2RM, from the "rm" in "warm" (its developer, 2026-12-21). A name holds no digit, so no keyword in it is ever read
KEYWORDS = ("sets", "reps", "rm", "int", "intensity", "rpe", "tempo", "rest", "sec", "min")
# a group letter starts every exercise line, or a one-word line can be taken for an import code; a day has at most 12
# exercises (plan.MAX_EXERCISES) and a plan no superset, so one letter each
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# what an exercise's name keeps: letters, spaces, hyphens and apostrophes. A comma starts a new part, a digit makes a
# keyword a parameter, a slash reads as a path, a colon as a rest; Markdown and anything past ASCII lands in the name
UNSAFE_NAME = re.compile(r"[^A-Za-z' -]+")
# a routine's name keeps its day's number too: "## Vitruvian Day 1 Upper body" is a name, never an exercise line
UNSAFE_TITLE = re.compile(r"[^A-Za-z0-9' -]+")
# the most characters a routine's name gets, the owner's pick: a day titled in a whole sentence came in as 84, wrapped
# in HeavySet's list and cut off on the routine's page (the owner's iPhone, 2026-12-23)
NAME_MOST = 32
# a name cut short never ends on one of these: "Lower body the"
JOINING = frozenset(("and", "or", "the", "a", "an", "of", "with", "to", "for", "in", "on", "then", "first"))
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
LEFT_OUT = "Not in HeavySet: {}{}; they stay in your plan."


def table():
    """Each catalog lift's plain name for HeavySet and where it comes from, and each timed item's words: the one place a
    name is changed. HeavySet has no fixed list of names to match (round 80c)."""
    with open(TABLE_PATH, encoding="utf-8") as f:
        return json.load(f)


def _kept(text, unsafe):
    folded = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    words = (w.strip("-'") for w in unsafe.sub(" ", folded).split())
    return re.sub(r"-{2,}", "-", " ".join(w for w in words if w))


def safe_name(text):
    """An exercise's name as every HeavySet reads it whole: no comma, digit, slash, colon, Markdown or accent."""
    return _kept(text, UNSAFE_NAME)


def safe_title(text):
    """A routine's or a folder's name: an exercise name's letters, and digits."""
    return _kept(text, UNSAFE_TITLE)


def routine_name(day, title):
    """ "Vitruvian Day 1 Upper body push": the day, then the title whole while the name fits in NAME_MOST characters,
    else as many of its words as fit, less any joining word they would end on."""
    start = " ".join(w for w in (ROUTINE, safe_title(day)) if w)
    words = safe_title(title).split()
    name = " ".join([start, *words])
    if len(name) <= NAME_MOST:
        return name
    while words and (len(name) > NAME_MOST or words[-1].lower() in JOINING):
        words.pop()
        name = " ".join([start, *words])
    return name


def rest(seconds):
    """Rest always as minutes and seconds: "3 min rest" reads as three seconds, and "90 seconds rest" also sets a
    90-second duration (its developer, 2026-12-21)."""
    return f"{seconds // 60}:{seconds % 60:02d} rest"


def reps(r):
    return f"{r[0]}-{r[1]} reps" if isinstance(r, list) else f"{r} reps"


def rpe(rir):
    """The plan's reps in reserve as HeavySet's RPE: 10 less the reps left (Zourdos 2016: RPE 10 = 0 in reserve)."""
    return f"{10 - rir} RPE"


def folder(start_date, nth=1):
    """The plan's own folder, "/Vitruvian Plan of Dec 21 2026"; a second plan accepted that day "Vitruvian Plan 2 of
    …"."""
    day = dt.date.fromisoformat(start_date)
    when = f"{MONTHS[day.month - 1]} {day.day} {day.year}"
    return f"/{FOLDER} of {when}" if nth <= 1 else f"/{FOLDER} {nth} of {when}"


def exercise_name(ex, t):
    """HeavySet's name for a catalog lift, as the table has it; a lift of the plan's own by its words, made safe."""
    row = t["exercises"].get(ex.get("id"))
    return row["name"] if row is not None else safe_name(ex.get("name")) or "Exercise"


def exercise_line(letter, name, ex, no_rir=False):
    """ "A. Bench Press, 4 sets, 6-8 reps, 8 RPE, 2:00 rest": the name and its parameters, nothing else; each
    parameter its number then its word, as the help page writes "3 sets, 8-12 reps, 3:30 rest"."""
    parts = [f"{letter}. {name}", f"{ex['sets']} sets", reps(ex["reps"])]
    if not no_rir and isinstance(ex.get("rir"), int):
        parts.append(rpe(ex["rir"]))
    return ", ".join(parts + [rest(ex["rest_s"])])


def routines(p, painted, catalog=None):
    """Each training day as a routine: its number in the plan, its title, its name, and a line for each lift. A day
    with no lift has no lines, and goes nowhere."""
    catalog = catalog if catalog is not None else profile.exercises()
    t = table()
    out = []
    for n, (raw, shown) in enumerate(zip(p.get("sessions") or [], painted.get("sessions") or [], strict=True), 1):
        lines = []
        for ex in raw.get("exercises") or []:
            if dose.kind_of(ex, catalog) != "lift":
                continue
            no_rir = (catalog.get(ex.get("id")) or {}).get("no_rir", False)
            lines.append(exercise_line(LETTERS[len(lines)], exercise_name(ex, t), ex, no_rir))
        title = " ".join(str(shown.get("title") or "").split())
        out.append({"day": n, "title": title, "name": routine_name(shown.get("day"), title), "lines": lines})
    return out


def routine_text(routine, path):
    """One routine: its name, its folder before its first exercise (a path after one ends the import there), its
    exercises. No blank line, Markdown or "---" (which starts the metadata block). With no path ("") HeavySet puts it
    in the folder picked on its folder screen."""
    return "\n".join([f"## {routine['name']}", *([path] if path else []), *routine["lines"]])


def text(rows, path):
    """Every routine with a lift, one after another, each naming the folder: pasted once, they land in one."""
    return "\n".join(routine_text(r, path) for r in rows if r["lines"])


def _said(items, word):
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"


def left_out(p, painted, rows, catalog=None):
    """What HeavySet's routines can't hold, named so nothing goes unsaid: the line under each exercise, each day's
    time, the timed work by its words, and a day with no lift. "" when nothing is left out."""
    catalog = catalog if catalog is not None else profile.exercises()
    t = table()
    shown = [e for s in painted.get("sessions") or [] for e in s.get("exercises") or []]
    items = []
    if any(e.get("cue") or e.get("workaround") for e in shown):
        items.append("form cues")
    if any(e.get("gear_shown") for e in shown):
        items.append("gear")
    if any(s.get("minutes") for s in painted.get("sessions") or []):
        items.append("each day's time")
    for s in p.get("sessions") or []:
        for ex in s.get("exercises") or []:
            if dose.kind_of(ex, catalog) in (None, "lift"):
                continue
            words = t["timed"].get(ex.get("id")) or " ".join(str(ex.get("name") or "").split())
            if words and words not in items:
                items.append(words)
    if not items:
        return ""
    empty = [r["title"] or f"day {r['day']}" for r in rows if not r["lines"]]
    days = f" (so no routine for {_said(empty, 'or')})" if empty else ""
    return LEFT_OUT.format(_said(items, "and"), days)
