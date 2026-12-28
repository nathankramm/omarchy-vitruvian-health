"""Copy for HeavySet (round 80): the shown plan's training days as HeavySet routines, one a training day, in the plain
text HeavySet imports, built here and sent nowhere. Its help page's syntax: "## Name", a "/Folder/Path" line, then
"A. Overhead Press, 3 sets, 8-12 reps, 3:30 rest"; and the rules HeavySet's developer gave in writing on 2026-12-21, so
every version reads it alike. Every exercise goes: a lift by its sets, reps, RPE and rest, a hold or cardio by its sets
and seconds (round 80h). A routine holds no note."""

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
LEFT_OUT = "Not in HeavySet: {}; they stay in your plan."
# a move done on each side is one line, its seconds for a side, so its name says so, as the plan's does: "Side plank,
# each side", never "one in each hand", which is how a carry is held
EACH_SIDE = re.compile(r"(?<!\bin )(?<!\bon )\b(?:each|per) (?:side|arm|leg|hand)\b", re.I)


def table():
    """Each catalog exercise's plain name for HeavySet and where it comes from, the lifts and the timed ones apart: the
    one place a name is changed. HeavySet has no fixed list of names to match (round 80c)."""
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
    """The plan's own folder, "/Vitruvian Plan of Dec 21 2026"; a second plan of that day sent to HeavySet "Vitruvian
    Plan 2 of …"."""
    day = dt.date.fromisoformat(start_date)
    when = f"{MONTHS[day.month - 1]} {day.day} {day.year}"
    return f"/{FOLDER} of {when}" if nth <= 1 else f"/{FOLDER} {nth} of {when}"


def exercise_name(ex, t):
    """HeavySet's name for a catalog exercise, as the table has it, a timed one's with the plan's "each side"; an
    exercise of the plan's own by its words, made safe."""
    row = t["exercises"].get(ex.get("id"))
    if row is not None:
        return row["name"]
    row = t["timed"].get(ex.get("id"))
    if row is None:
        return safe_name(ex.get("name")) or "Exercise"
    side = EACH_SIDE.search(str(ex.get("name") or ""))
    return f"{row['name']} {side.group(0).title()}" if side else row["name"]


def exercise_line(letter, name, ex, no_rir=False):
    """ "A. Bench Press, 4 sets, 6-8 reps, 8 RPE, 2:00 rest": the name and its parameters, nothing else; each
    parameter its number then its word, as the help page writes "3 sets, 8-12 reps, 3:30 rest"."""
    parts = [f"{letter}. {name}", f"{ex['sets']} sets", reps(ex["reps"])]
    if not no_rir and isinstance(ex.get("rir"), int):
        parts.append(rpe(ex["rir"]))
    return ", ".join(parts + [rest(ex["rest_s"])])


def timed_line(letter, name, ex, kind):
    """ "A. Plank, 3 sets, 30 seconds, 1:00 rest": a hold or cardio, its seconds the duration HeavySet keeps for a timed
    exercise (the owner's iPhone, 2026-12-27), never with reps. Intervals are a set a round, the hard piece its seconds
    and the easy piece its rest; steady cardio is one set of all its time, with nothing to rest for."""
    if kind == "hold":
        sets, seconds, pause = ex["sets"], ex["seconds"], [rest(ex["rest_s"])]
    elif ex["effort"] == "intervals":
        sets, seconds, pause = dose.rounds(ex), ex["hard_s"], [rest(ex["easy_s"])]
    else:
        sets, seconds, pause = 1, ex["minutes"] * 60, []
    return ", ".join([f"{letter}. {name}", f"{sets} set{'' if sets == 1 else 's'}", f"{seconds} seconds", *pause])


def routines(p, painted, catalog=None):
    """Each training day as a routine: its number in the plan, its name, a line for each exercise in the plan's order,
    and the names of its timed ones."""
    catalog = catalog if catalog is not None else profile.exercises()
    t = table()
    out = []
    for n, (raw, shown) in enumerate(zip(p.get("sessions") or [], painted.get("sessions") or [], strict=True), 1):
        lines, timed = [], []
        for letter, ex in zip(LETTERS, raw.get("exercises") or [], strict=False):
            kind, name = dose.kind_of(ex, catalog), exercise_name(ex, t)
            if kind == "lift":
                no_rir = (catalog.get(ex.get("id")) or {}).get("no_rir", False)
                lines.append(exercise_line(letter, name, ex, no_rir))
            else:
                lines.append(timed_line(letter, name, ex, kind))
                timed.append(name)
        out.append(
            {"day": n, "name": routine_name(shown.get("day"), shown.get("title")), "lines": lines, "timed": timed}
        )
    return out


def timed_names(rows):
    """The plan's timed exercises as HeavySet will list them, each once, in the plan's order: the ones the person turns
    Timed Exercise on for, since an import adds a new one as a reps exercise and can't (the owner's iPhone,
    2026-12-27)."""
    return list(dict.fromkeys(name for r in rows for name in r["timed"]))


def routine_text(routine, path):
    """One routine: its name, its folder before its first exercise (a path after one ends the import there), its
    exercises. No blank line, Markdown or "---" (which starts the metadata block). With no path ("") HeavySet puts it
    in the folder picked on its folder screen."""
    return "\n".join([f"## {routine['name']}", *([path] if path else []), *routine["lines"]])


def text(rows, path):
    """Every routine, one after another, each naming the folder: pasted once, they land in one."""
    return "\n".join(routine_text(r, path) for r in rows)


def listed(items):
    """ "Plank", or "Plank, Rowing and Side Plank Each Side"."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def left_out(p, painted):
    """What HeavySet's routines can't hold, named so nothing goes unsaid: the lines under each exercise, a weight
    the plan states, each day's time, a hold's seconds in reserve (HeavySet's RPE is for reps) and how hard steady
    cardio is. "" when nothing is left out."""
    exercises = [e for s in p.get("sessions") or [] for e in s.get("exercises") or []]
    shown = [e for s in painted.get("sessions") or [] for e in s.get("exercises") or []]
    items = []
    if any(e.get("cue") or e.get("workaround") for e in shown):
        items.append("form cues")
    if any(e.get("gear_shown") for e in shown):
        items.append("gear")
    if any(str(e.get("load") or "").strip() for e in exercises):
        items.append("weights")
    if any(s.get("minutes") for s in painted.get("sessions") or []):
        items.append("each day's time")
    if any("left_s" in e for e in exercises):
        items.append("each hold's seconds in reserve")
    if any(e.get("effort") in dose.TALK for e in exercises):
        items.append("steady cardio's pace")
    if any(e.get("bad_weather") for e in shown):
        items.append("the bad-weather swaps")
    return LEFT_OUT.format(listed(items)) if items else ""
