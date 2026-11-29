"""A night's time zone (round 50, D452): a night counts on the morning its sleep ended, in the zone it ended in, so its
date says which zone when that isn't the computer's own on that day ("Nov 27 (UTC+9)")."""

import datetime as dt
import re

from .clock import day_of

# what an entry keeps: the UTC offset of the wake that dated it, as Apple Health, Health Connect and WHOOP each give it
KEPT = re.compile(r"^([+-])(\d{2}):([0-5]\d)$")
# the widest offset in use (UTC+14); anything past it is no zone
WIDEST = dt.timedelta(hours=14)
# the computer's offsets on a day are read at its start, noon and end: on a day its clocks change it has two
DAY_TIMES = (dt.time(0, 0), dt.time(12, 0), dt.time(23, 59))
MINUS = "−"


def kept(stamp):
    """The UTC offset of an aware time as an entry keeps it ("+09:00", "-05:30"); None for a time without one."""
    offset = stamp.utcoffset() if stamp is not None else None
    if offset is None or abs(offset) > WIDEST:
        return None
    minutes = int(abs(offset).total_seconds()) // 60
    sign = "-" if offset < dt.timedelta(0) else "+"
    return f"{sign}{minutes // 60:02d}:{minutes % 60:02d}"


def offset_of(text):
    """An entry's kept offset as a timedelta; None when it keeps none that is one."""
    m = KEPT.match(text) if isinstance(text, str) else None
    if not m:
        return None
    offset = dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3)))
    if offset > WIDEST:
        return None
    return -offset if m.group(1) == "-" else offset


def home_offsets(day):
    """The computer's own UTC offsets on that day, from its time zone's rules."""
    out = set()
    for at in DAY_TIMES:
        try:
            out.add(dt.datetime.combine(day, at).astimezone().utcoffset())
        except (OverflowError, OSError, ValueError):
            continue
    return out


def said(offset):
    """An offset as a person reads it: "UTC", "UTC+9", "UTC−5", "UTC+5:30"."""
    if not offset:
        return "UTC"
    minutes = int(abs(offset).total_seconds()) // 60
    hours, rest = divmod(minutes, 60)
    sign = MINUS if offset < dt.timedelta(0) else "+"
    return f"UTC{sign}{hours}" + (f":{rest:02d}" if rest else "")


def away(entry):
    """The zone a night's date was read in, as said, when the computer's own zone was another that day; "" for every
    other entry and every night in the computer's own zone."""
    offset = offset_of(entry.get("zone"))
    if offset is None:
        return ""
    try:
        day = day_of(entry["date"])
    except (KeyError, TypeError, ValueError):
        return ""
    return "" if offset in home_offsets(day) else said(offset)


def dated(text, entry):
    """A date as shown, with its night's zone after it when that zone isn't the computer's."""
    zone = away(entry)
    return f"{text} ({zone})" if zone else text
