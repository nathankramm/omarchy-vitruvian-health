"""The effective record: supersedes and voids applied, the same-day winner (§5.3), dictionary
metrics only (D163)."""

import datetime as dt

from . import device_words, dictionary
from .clock import day_of, time_order

# §5.3: a hand-entered value beats a document, which beats an import (D140: any export), on the same day
PRIORITY = {
    "checkin": 3,
    "quick": 3,
    "onboarding": 3,
    "details": 3,
    "document": 2,
    "apple_health": 1,
    "health_connect": 1,
    "whoop": 1,
    "health_auto_export": 1,
}


def written(entry):
    """The value and unit an entry reads as: the user's fix over the document's words, with `orig`
    kept as the audit trail (Q10). A fix saved before `fixed` existed reads as the stored value."""
    if entry.get("fixed"):
        return entry["fixed"]
    if entry.get("fixed_by_user"):
        return {"value": f"{entry['value']:g}", "unit": entry["unit"]}
    return entry.get("orig") or {}


def _day(entry):
    try:
        return day_of(entry["date"])
    except (KeyError, TypeError, ValueError):
        return None


# a daily value (resting heart rate, HRV, sleep, steps) is the device's own: on one day a native import's beats one
# read from a document, a CSV through the agent, so the day is never counted twice and never the copy's (round 26)
DAILY_DOCUMENT = 0.5
# blood pressure is every reading, never one a day (daily.EVERY_READING)
ONE_A_DAY = ("resting_hr", "hrv_sdnn", "hrv_rmssd", "sleep_total", "steps")


def priority(entry):
    if entry.get("source") == "document" and entry.get("metric") in ONE_A_DAY:
        return DAILY_DOCUMENT
    return PRIORITY.get(entry.get("source"), 0)


def sort_key(entry, standing=None):
    return (
        _day(entry),
        priority(entry),
        # within a day, by the instant each names (round 23)
        time_order(entry.get("date")),
        # two devices' daily values of one day: the device with more days of it, never the export added last
        # (round 37, R33-G-4)
        (standing or {}).get(_device(entry), (0, "")),
        # one device's day twice, from its readings and from a summary of them (Health Auto Export's Summary, round
        # 78): the readings' value, whichever was added last
        not entry.get("summary"),
        time_order(entry.get("recorded")),
        entry["id"],
    )


def _device(entry):
    """A daily value's device or app: (metric, its fingerprint), one for an earlier version's kept name and its token
    (round 79, item 112), else (metric, the export)."""
    return entry.get("metric"), device_words.identity(entry.get("source_name")) or str(entry.get("source") or "")


def standing(entries):
    """{(metric, device): (days, name)} for the daily values devices import: on a day two report, each a day's mean
    with no instant of its own, the one with more days of that metric in the record counts, then by name, as one
    export's own days are chosen (D29); never the export added last, which used to win the day (round 33, G-4)."""
    days = {}
    for e in entries:
        if e.get("metric") in ONE_A_DAY and priority(e) == PRIORITY["apple_health"]:
            days.setdefault(_device(e), set()).add(_day(e))
    return {device: (len(seen), device[1]) for device, seen in days.items()}


def _taken_by_today(entry, day, today):
    """A value dated tomorrow that was entered, or read, at an instant that is today here: the clock moved west since
    (a trip, a time zone change), and a weigh-in saved in Auckland was hidden in Los Angeles until midnight (round 35,
    F-8; R30-F-6). A hand entry's day is its local day when entered, so its `recorded` says when; another value's own
    stamp does, when it names its offset. A bare date ahead of today is still not current."""
    if (day - today).days != 1:
        return False
    stamp = entry.get("recorded") if PRIORITY.get(entry.get("source")) == PRIORITY["checkin"] else entry.get("date")
    if not isinstance(stamp, str) or len(stamp) <= 10:
        return False
    try:
        instant = dt.datetime.fromisoformat(stamp)
    except ValueError:
        return False
    return instant.tzinfo is not None and instant.astimezone().date() <= today


def voided(entries):
    """Ids a void that still counts withdraws: newest first, a void only counts while no later void withdraws it
    (Restore, D173)."""
    out = set()
    for e in reversed(entries):
        if e.get("void") and e.get("supersedes") and e["id"] not in out:
            out.add(e["supersedes"])
    return out


def gone(entries):
    """Ids no longer in the effective record. A void entry withdraws the entry it supersedes and
    that entry's own supersede with it, so what it had replaced is current again (D167). A void can
    itself be voided (Restore, D173). A value that stands replaces what it superseded, and below each withdrawn value
    what that one had replaced: removing a middle import run left the first run's value live beside the newest (round
    38, B-5)."""
    withdrawn = voided(entries)
    by_id = {e["id"]: e for e in entries}
    replaced = set()
    for e in entries:
        if e.get("supersedes") and e["id"] not in withdrawn:
            replaced |= _replaced_by(by_id, e, withdrawn)
    return replaced | withdrawn


def _replaced_by(by_id, entry, withdrawn):
    """The ids `entry` replaces: its target, and through each withdrawn value under it, that value's own target. A void
    replaces only its target."""
    out = {entry["supersedes"]}
    if entry.get("void"):
        return out
    below = by_id.get(entry["supersedes"])
    while below is not None and below["id"] in withdrawn and below.get("supersedes") not in (None, *out):
        out.add(below["supersedes"])
        below = by_id.get(below["supersedes"])
    return out


class Record:
    def __init__(self, entries, today):
        self.all = entries
        replaced = gone(entries)
        live = []
        for e in entries:
            if e["id"] in replaced or e.get("void"):
                continue
            # D163: a value saved unmapped, or under a metric since removed, stays in the file and
            # is never shown or carried
            if dictionary.get(e.get("metric")) is None:
                continue
            day = _day(e)
            # a future-dated value is not current yet
            if day is None or (day > today and not _taken_by_today(e, day, today)):
                continue
            live.append(e)
        self.entries = live
        self._by_metric = {}
        ranks = standing(live)
        # which device counts on a day two report, for Health to name (round 38, G-8)
        self.ranks = ranks
        for e in sorted(live, key=lambda e: sort_key(e, ranks)):
            self._by_metric.setdefault(e.get("metric"), []).append(e)

    def of(self, metric):
        """Entries of a metric, oldest first, the same-day winner last of its day (§5.3)."""
        return self._by_metric.get(metric, [])

    def current(self, metric):
        rows = self.of(metric)
        return rows[-1] if rows else None

    def daily(self, metric):
        """{day: that day's winner (§5.3)}."""
        return {_day(e): e for e in self.of(metric)}

    def keys(self):
        """Import keys of the effective record (Apple Health, Health Connect): {key: entry}."""
        return {e["key"]: e for e in self.entries if e.get("key")}

    def latest_day(self, metric):
        e = self.current(metric)
        return _day(e) if e else None
