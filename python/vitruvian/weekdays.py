"""Which days of the week Your setup trains on (round 70): an optional detail beside days per week, set by the person
in Your setup or by Ask's agent after the person's yes. Stored by id in the week's order, said in plain words
("Monday to Thursday"), and a plan's days named by them; with none set, everything is as before."""

import re

# Monday first, as Vitruvian's weeks are (ask_history's Monday weeks)
DAYS = (
    ("mon", "Monday", "Mon"),
    ("tue", "Tuesday", "Tue"),
    ("wed", "Wednesday", "Wed"),
    ("thu", "Thursday", "Thu"),
    ("fri", "Friday", "Fri"),
    ("sat", "Saturday", "Sat"),
    ("sun", "Sunday", "Sun"),
)
IDS = tuple(d[0] for d in DAYS)
NAMES = {d[0]: d[1] for d in DAYS}
SHORT = {d[0]: d[2] for d in DAYS}
# a day as a form or an agent may give it: "mon", "Monday"
BY_WORD = {**{d: d for d in IDS}, **{name.lower(): d for d, name in NAMES.items()}}
# a session's name that opens with its weekday: "Monday: upper body", "Thursday – lower"
SESSION_DAY = re.compile(r"(" + "|".join(NAMES.values()) + r")\b\s*[:·.,–—-]?\s*(.*)", re.I | re.S)
# the run of days said as one: three or more in a row read "Monday to Wednesday"
RUN = 3


def ordered(ids):
    """The ids in the week's order."""
    return [d for d in IDS if d in ids]


def check(raw, days):
    """(the weekdays as stored, errors): a list of distinct day ids, as many as `days`, in the week's order; [] for
    none. A form's or an agent's list in any order and case."""
    if raw is None or raw == []:
        return [], []
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        return [], ["weekdays must be a list of days"]
    said = [BY_WORD.get(x.strip().lower(), "") for x in raw]
    if not all(said):
        return [], ["weekdays must be days of the week"]
    if len(set(said)) != len(said):
        return [], ["weekdays must name each day once"]
    if isinstance(days, int) and len(said) != days:
        return [], [f"weekdays must name {days} {'day' if days == 1 else 'days'}, as many as Days per week, or none"]
    return ordered(said), []


def saved(prof):
    """The setup's weekdays when they hold up (known, distinct, as many as its days), else []: a file placed by hand or
    by Restore never names more days than it trains."""
    raw = (prof or {}).get("weekdays")
    found, errors = check(raw, (prof or {}).get("days_per_week"))
    return [] if errors else found


def _runs(ids):
    """The ids in runs of consecutive days."""
    out = []
    for d in ordered(ids):
        if out and IDS.index(d) == IDS.index(out[-1][-1]) + 1:
            out[-1].append(d)
        else:
            out.append([d])
    return out


def said(ids):
    """ "Monday to Thursday", "Monday, Wednesday and Friday", "Monday to Wednesday and Friday"; "" for none."""
    parts = []
    for run in _runs(ids):
        if len(run) >= RUN:
            parts.append(f"{NAMES[run[0]]} to {NAMES[run[-1]]}")
        else:
            parts += [NAMES[d] for d in run]
    if len(parts) < 2:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def names(ids):
    """The days' full names, in the week's order."""
    return [NAMES[d] for d in ordered(ids)]


def session_day(name):
    """The weekday a session's name opens with, as an id, or ""."""
    found = SESSION_DAY.match(str(name or "").strip())
    return found.group(1).lower()[:3] if found else ""


def session_parts(name):
    """(the weekday's name, the rest) for a name that opens with one, else None."""
    found = SESSION_DAY.match(str(name or "").strip())
    return (NAMES[found.group(1).lower()[:3]], found.group(2)) if found else None


def plan_reasons(sessions, prof):
    """plan-check's refusals when Your setup names its days: each session opens with one of them ("Monday: upper
    body"), no day twice, in the week's order. A plan may use fewer days than the setup, as it may today."""
    days = saved(prof)
    if not days or not isinstance(sessions, list):
        return []
    out, seen = [], []
    for i, s in enumerate(sessions):
        name = s.get("name") if isinstance(s, dict) else None
        if not isinstance(name, str):
            continue
        day = session_day(name)
        if not day:
            out.append(f'sessions[{i}] ("{name}") must open with its day: Your setup trains on {said(days)}')
        elif day not in days:
            out.append(f'sessions[{i}] ("{name}") is on {NAMES[day]}: Your setup trains on {said(days)}')
        elif day in seen:
            out.append(f'sessions[{i}] ("{name}"): {NAMES[day]} has a session already')
        elif seen and IDS.index(day) < IDS.index(seen[-1]):
            out.append(f'sessions[{i}] ("{name}"): the days go in the week\'s order, Monday first')
        if day:
            seen.append(day)
    return out
