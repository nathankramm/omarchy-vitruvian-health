"""How one plan reads on the Plan tab and on its PDF (round 20): a day's label and title, a dose's work and what
follows it, the equipment an exercise's name doesn't already say, and progression's kinds. The tab and the page
both read these, so they show one plan one way."""

import re

from . import plan_progression, profile, weekdays

# "Day 1: upper body" opens as "Day 1" and "Upper body" (D195)
DAY_NAME = re.compile(r"(day\s+\d+)\b\s*[:·.,–—-]?\s*(.*)", re.I | re.S)
# between a dose's parts: "4 × 6–8 reps · rest 120 s · 2 reps in reserve"
SEPARATOR = " · "
# Words that say an item in the name of an exercise that uses it, beyond the words that name it anywhere
# (equipment.json's equipment_words, plan-check's): "Easy row" is on the rower, "Bench press" on the flat bench.
# Only the tab reads these, so plan-check never reads "row" as a rower
SAID_TOO = {
    "rower": ("row", "rows", "rowing"),
    "bench_flat": ("bench",),
    "bench_incline": ("incline",),
    "plyo_box": ("box",),
    "medicine_ball": ("ball",),
    "jump_rope": ("rope", "skipping"),
    "battle_ropes": ("rope", "ropes"),
    "stair_climber": ("stair", "stairs"),
}


def day_parts(n, name):
    """The band's label and title: the name's own "Day 1", or the day's place in the plan when the name has
    none, and the rest of the name with its first letter a capital."""
    found = DAY_NAME.fullmatch(name.strip())
    # a plan on Your setup's days opens each with its weekday: "Monday: upper body" (round 70)
    on_day = weekdays.session_parts(name)
    if found:
        label, title = found.group(1), found.group(2)
    elif on_day:
        label, title = on_day
    else:
        label, title = f"Day {n}", name.strip()
    return label, title[:1].upper() + title[1:]


def dose_parts(prescription):
    """The work, sets × reps or the minutes, and what follows it, the load, rest and reserve, each part whole.
    A plan's own words for a dose (format 3) are all work."""
    if not prescription:
        return "", []
    work, *details = prescription.split(SEPARATOR)
    return work, details


def _says(name, phrase):
    return re.search(r"\b" + re.escape(phrase.lower()) + r"\b", name.lower()) is not None


def said(name, key):
    """Whether an exercise's name already says the item it uses: "Dumbbell curl" says its dumbbells."""
    words = (*profile.equipment_words().get(key, ()), *SAID_TOO.get(key, ()))
    return any(_says(name, w) for w in words)


def gear_shown(ex, catalog, labels):
    """The equipment the tab shows under an exercise: only what its name doesn't already say, and never
    bodyweight, which is no equipment. "" when the name says it all. The user's own "other" item is shown
    unless the name holds it whole (D159)."""
    name = ex.get("name", "")
    if ex.get("id") == "other":
        item = ex.get("item") or ""
        return "" if item and _says(name, item) else item
    keys = (catalog.get(ex.get("id")) or {}).get("equipment", [])
    unsaid = [k for k in keys if k not in profile.always_keys() and not said(name, k)]
    return ", ".join(labels.get(k, k) for k in unsaid)


def progression_rows(lines):
    """One row per kind (D190): the kind without its colon, and its line. A line led by no kind, a format-7
    plan's one line, has no kind and takes the row's whole width."""
    rows = []
    for line in lines:
        label = next((label for label in plan_progression.LABELS.values() if line.startswith(f"{label} ")), "")
        if label:
            rows.append({"kind": label[:-1], "text": line[len(label) + 1 :]})
        else:
            rows.append({"kind": "", "text": line})
    return rows
