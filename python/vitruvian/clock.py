"""Today and now; tests pin them with VITRUVIAN_TODAY (§7) and VITRUVIAN_NOW."""

import datetime as dt
import os


def today(env=None):
    env = os.environ if env is None else env
    pinned = env.get("VITRUVIAN_TODAY")
    if pinned:
        return dt.date.fromisoformat(pinned)
    return dt.date.today()


def now(env=None):
    """Aware local time to the second. A pinned day is noon local."""
    env = os.environ if env is None else env
    if env.get("VITRUVIAN_NOW"):
        stamp = dt.datetime.fromisoformat(env["VITRUVIAN_NOW"])
        return stamp if stamp.tzinfo else stamp.astimezone()
    if env.get("VITRUVIAN_TODAY"):
        return dt.datetime.combine(today(env), dt.time(12, 0)).astimezone()
    return dt.datetime.now().astimezone().replace(microsecond=0)


def iso(stamp):
    return stamp.isoformat(timespec="seconds")


def time_order(value):
    """A date or a stamp's place in time, to sort by: a stamp that names its offset by the instant it names, so two
    stamps in different offsets (a daylight-saving change, a trip) sort as they happened, never as text (round 23).
    A bare date comes before any time that day; a stamp without an offset keeps its text."""
    text = "" if value is None else str(value)
    if len(text) <= 10:
        return (0, text)
    try:
        stamp = dt.datetime.fromisoformat(text)
    except ValueError:
        return (1, text)
    if stamp.tzinfo is None:
        return (1, text)
    # year 1 ahead of UTC has no instant: it keeps its text, never fails a view (round 33, M12)
    try:
        return (1, stamp.astimezone(dt.UTC).isoformat())
    except OverflowError:
        return (1, text)


def day_of(value):
    """The calendar day of a date or a full timestamp string."""
    return dt.date.fromisoformat(str(value)[:10])
