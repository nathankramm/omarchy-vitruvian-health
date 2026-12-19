"""Copy for Liftosaur (round 76): the shown plan's training days as a Liftosaur program, its text in Liftoscript and the
link that carries it whole, built here and sent nowhere. Only the days go: no body number, food, summary or Limits."""

import base64
import gzip
import json
import os
import re

from . import dose, plan_rows, profile, weekdays
from .dictionary import PLUGIN_ROOT

TABLE_PATH = os.path.join(PLUGIN_ROOT, "data", "liftosaur.json")

PROGRAM_NAME = "Vitruvian plan"
# one id for every plan, so a second import asks before it overwrites the first (Liftosaur's thunks.ts)
PROGRAM_ID = "vitruvian"
WEEK_NAME = "Week 1"
# Liftosaur's rest timer where a set names none; every set here names its own
TIMER_S = 180
LINK = "https://www.liftosaur.com/program?data="
# what Liftosaur's encoder puts before the gzip's base64, all of it base64 again (src/utils/encoder.ts)
DATA_URL = "data:application/octet-stream;base64,"
# what a line of Liftoscript may not hold in a name: the grammar's separators, a label's colon, the equipment's comma
UNSAFE_NAME = re.compile(r"[^A-Za-z0-9' -]+")
NOTE_SEPARATOR = " · "
# base64's three symbols a query can't carry as they are, as Liftosaur's own link writes them (URLSearchParams,
# src/utils/encoder.ts); the engine imports nothing of urllib (§10)
QUERY_ESCAPES = {"+": "%2B", "/": "%2F", "=": "%3D"}


def table():
    """Each catalog exercise as Liftosaur names it, and Liftosaur's own built-in names (data/liftosaur.json)."""
    with open(TABLE_PATH, encoding="utf-8") as f:
        return json.load(f)


def one_line(text):
    """A line as Liftosaur takes it: every line break, of any kind, a space, and no run of spaces."""
    return " ".join(str(text or "").split())


def safe_name(name):
    """A name of the person's own exercise as Liftoscript reads it: letters, digits, spaces, hyphens and apostrophes."""
    return " ".join(UNSAFE_NAME.sub(" ", one_line(name)).split()) or "Exercise"


def custom_id(name):
    """A custom exercise's id from its name: no underscore, which Liftosaur reads as the equipment's start."""
    return "vitruvian" + re.sub(r"[^a-z0-9]", "", name.lower())


def _named(ex, kind, t):
    """(name, equipment or None, whether it is the person's own exercise, the catalog id or None)."""
    row = t["exercises"].get(ex.get("id"))
    if row is not None:
        return row["name"], row.get("equipment"), bool(row.get("custom")), ex["id"]
    name = safe_name(ex.get("name"))
    builtin = next((b for b in t["builtins"] if b.lower() == name.lower()), None)
    # a name Liftosaur has built in stays its own: a custom of that name would take it over in every program
    return (builtin, None, False, None) if builtin else (name, None, True, None)


def _effort(ex, kind, verb, no_rir):
    """What leads the note: the reserve for a lift, the hold and its rest for a hold, the minutes for cardio."""
    if kind == "cardio":
        return dose.text(ex, kind)
    if kind == "hold":
        left = f"{NOTE_SEPARATOR}{ex['left_s']} s in reserve" if "left_s" in ex else ""
        return f"{verb} {ex['seconds']} s, rest {ex['rest_s']} s{left}"
    if no_rir:
        return ""
    return f"{'1 rep' if ex['rir'] == 1 else str(ex['rir']) + ' reps'} in reserve"


def ready(p, catalog):
    """Whether every day's every dose is the plan's own numbers, which Liftosaur's sets are written from: a plan with
    its doses in its own words (format 3), or none, has nothing for its sets."""
    sessions = p.get("sessions") or []
    return bool(sessions) and all(
        s.get("exercises") and dose.session_minutes(s["exercises"], catalog, p.get("format")) is not None
        for s in sessions
    )


def _says(line, phrase):
    return re.search(r"\b" + re.escape(phrase.lower()) + r"\b", line.lower()) is not None


def gear_note(line, ex, catalog, labels):
    """The equipment Liftosaur's line doesn't already say, as the tab says what a name doesn't: "rack" beside
    "Bench Press, Barbell". A label of two items says each one apart ("barbell, rack")."""
    if ex.get("id") == "other":
        item = one_line(ex.get("item"))
        return "" if not item or _says(line, item) else item
    keys = (catalog.get(ex.get("id")) or {}).get("equipment", [])
    out = []
    for key in (k for k in keys if k not in profile.always_keys()):
        parts = labels.get(key, key).split(", ")
        if len(parts) == 1:
            out += [] if plan_rows.said(line, key) else parts
            continue
        words = set(profile.equipment_words().get(key, ()))
        out += [p for p in parts if not (p in words and plan_rows.said(line, key)) and not _says(line, p)]
    return ", ".join(out)


def _sets(ex, kind):
    """The sets as Liftoscript writes them: "4x6-8 120s", a hold's "3x1 30s|60s", a row's "1x1 1800s|0s", and
    intervals' rounds, each its hard and easy seconds, on their own ("6x1 60s|90s auto")."""
    if kind == "lift":
        reps = ex["reps"]
        said = f"{reps[0]}-{reps[1]}" if isinstance(reps, list) else str(reps)
        return f"{ex['sets']}x{said} {ex['rest_s']}s"
    if kind == "hold":
        return f"{ex['sets']}x1 {ex['seconds']}s|{ex['rest_s']}s"
    if ex["effort"] == "intervals":
        return f"{dose.rounds(ex)}x1 {ex['hard_s']}s|{ex['easy_s']}s auto"
    return f"1x1 {ex['minutes'] * 60}s|0s"


def _labels(rows):
    """A label for each exercise Liftosaur would find twice in a day, which it refuses: the cardio's efforts when they
    differ ("easy: Rowing", "intervals: Rowing"), else a, b, c."""
    groups = {}
    for i, r in enumerate(rows):
        groups.setdefault((r["name"].lower(), (r["equipment"] or "").lower()), []).append(i)
    labels = [""] * len(rows)
    for same in (g for g in groups.values() if len(g) > 1):
        efforts = [rows[i]["effort_word"] for i in same]
        named = all(efforts) and len(set(efforts)) == len(efforts)
        for n, i in enumerate(same):
            labels[i] = efforts[n] if named else "abcdefghijklmnopqrstuvwxyz"[n % 26]
    return labels


def _row(ex, shown, catalog, labels, t):
    kind = dose.kind_of(ex, catalog)
    name, equipment, custom, _ = _named(ex, kind, t)
    entry = catalog.get(ex.get("id")) or {}
    row = t["exercises"].get(ex.get("id")) or {}
    written = f"{name}, {equipment}" if equipment else name
    notes = [
        _effort(ex, kind, row.get("verb", "Hold"), entry.get("no_rir")),
        one_line(shown.get("cue")),
        one_line(shown.get("workaround")),
        gear_note(written, ex, catalog, labels),
    ]
    return {
        "name": name,
        "equipment": equipment,
        "custom": custom,
        "written": written,
        "sets": _sets(ex, kind),
        "note": NOTE_SEPARATOR.join(n for n in notes if n),
        "effort_word": ex.get("effort") if kind == "cardio" else "",
    }


def _exercise_text(rows):
    lines = []
    for label, r in zip(_labels(rows), rows, strict=True):
        if r["note"]:
            lines.append(f"// {r['note']}")
        lines.append(f"{label + ': ' if label else ''}{r['written']} / {r['sets']} / warmup: none")
    return "\n".join(lines) + "\n"


def _day_name(raw, shown):
    """The day's title, and its weekday before it when Your setup names the days ("Monday: Upper body")."""
    title = one_line(shown.get("title"))
    return f"{shown['day']}: {title}" if weekdays.session_parts(raw.get("name")) else title


def _week_description(painted):
    """Progression, a line per kind, and the habits: Liftosaur shows each "- " line as one of a list."""
    lines = [f"- {one_line(line)}" for line in painted.get("progression") or []]
    return "\n".join(lines + [f"- Habit: {one_line(h)}" for h in painted.get("habits") or []])


def days(p, painted, catalog=None):
    """Each training day as Liftosaur's program holds it, and the rows behind it: from the plan's doses and the tab's
    own words for its days, cues and workarounds."""
    catalog = catalog if catalog is not None else profile.exercises()
    labels, t = profile.equipment_labels(), table()
    out, rows = [], []
    for raw, shown in zip(p.get("sessions") or [], painted.get("sessions") or [], strict=True):
        day_rows = [
            _row(ex, row, catalog, labels, t)
            for ex, row in zip(raw.get("exercises") or [], shown.get("exercises") or [], strict=True)
        ]
        rows += day_rows
        minutes = one_line(shown.get("minutes"))
        day = {"name": _day_name(raw, shown), "exerciseText": _exercise_text(day_rows)}
        if minutes:
            day["description"] = f"{minutes[:1].upper()}{minutes[1:]}."
        out.append(day)
    return out, rows


def custom_exercises(rows, t=None):
    """The person's own exercises the program names, one per name, each with the equipment it is written with."""
    t = t if t is not None else table()
    found = {}
    for r in (r for r in rows if r["custom"]):
        found.setdefault(r["name"], [])
        if r["equipment"] and t["equipment"][r["equipment"]] not in found[r["name"]]:
            found[r["name"]].append(t["equipment"][r["equipment"]])
    images = {row["name"]: row["image"] for row in t["exercises"].values() if row.get("image")}
    out = {}
    for name, equipment in found.items():
        ex = {
            "vtype": "custom_exercise",
            "id": custom_id(name),
            "name": name,
            "isDeleted": False,
            "meta": {"bodyParts": [], "targetMuscles": [], "synergistMuscles": [], "sortedEquipment": equipment},
        }
        if equipment:
            ex["defaultEquipment"] = equipment[0]
        if name in images:
            ex["reuseImageFrom"] = {"id": images[name][0], "equipment": images[name][1]}
        out[ex["id"]] = ex
    return out


def export(p, painted, catalog=None):
    """Liftosaur's v2 export of the plan (src/pages/planner/models/types.ts), and its rows."""
    t = table()
    week_days, rows = days(p, painted, catalog)
    week = {"name": WEEK_NAME, "days": week_days}
    description = _week_description(painted)
    if description:
        week["description"] = description
    payload = {
        "type": "v2",
        "version": t["version"],
        "id": PROGRAM_ID,
        "program": {"vtype": "planner", "name": PROGRAM_NAME, "weeks": [week]},
        "settings": {"exercises": custom_exercises(rows, t), "timer": TIMER_S},
    }
    return payload, rows


def full_text(payload):
    """The program as Liftosaur's editor shows it whole (PlannerProgram_generateFullText): the week's description,
    "# Week 1", then each day's description, "## name" and its exercises."""
    text = ""
    for week in payload["program"]["weeks"]:
        if "description" in week:
            text += "\n".join(f"// {line}" if line else "//" for line in week["description"].split("\n")) + "\n"
        text += f"# {week['name']}\n"
        for day in week["days"]:
            if "description" in day:
                text += "\n".join(f"// {line}" for line in day["description"].split("\n")) + "\n"
            text += f"## {day['name']}\n{day['exerciseText']}\n\n"
        text += "\n"
    return text


def shown_text(payload):
    """The full text as Liftosaur's editor shows it, two blank lines between days, without the ones after the last."""
    return full_text(payload).strip("\n")


def link(payload):
    """The link Liftosaur's own Copy link makes, built here: the export's JSON gzipped, in base64 behind a data URL,
    all of it base64 again (src/utils/encoder.ts), as /program?data= (src/models/program.ts)."""
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    inner = base64.b64encode(gzip.compress(data, compresslevel=9, mtime=0)).decode("ascii")
    outer = base64.b64encode((DATA_URL + inner).encode("ascii")).decode("ascii")
    return LINK + "".join(QUERY_ESCAPES.get(ch, ch) for ch in outer)
