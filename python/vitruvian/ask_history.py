"""A metric's history as Ask your agent reads it (D525, D526): each day's value as Vitruvian counts it, where it came
from, and weekly averages, in the person's units. The brief and the read-only verbs share it, so they never differ."""

import datetime as dt

from . import changelog, dictionary, import_runs, trends, units, views_add
from .clock import day_of
from .record import written

# where a value came from, in Records' own words: a check-in, a weigh-in, an import by its product (D174)
SOURCE_WORDS = {**changelog.HAND, "details": "Your details", **import_runs.NAMES}
# a source Vitruvian has no word for: said plainly, never a code
OTHER_SOURCE = "Saved"


def document_kinds(record):
    """{entry id: its document's kind}: "Lab report", "WHOOP export", "Typed note"; never a file's name, which can say
    anything (round 28, review #2)."""
    out = {}
    for entries in changelog.adds(record).values():
        kind = changelog.kind_name(entries)
        out.update({e["id"]: kind for e in entries})
    return out


def source_word(entry, kinds):
    if entry.get("source") == "document":
        return kinds.get(entry["id"], "Document")
    return SOURCE_WORDS.get(entry.get("source"), OTHER_SOURCE)


def is_lab(metric):
    return dictionary.get(metric)["group"] == "labs"


def lab_text(entry):
    """A lab's value and unit as the lab wrote them, as Health shows it (§6.10 step 7)."""
    shown = written(entry)
    return units.with_unit(views_add.as_written(entry, shown), str(shown.get("unit") or entry["unit"]))


def lab_range(metric, entry):
    """The lab's printed range as Health shows it, or ""."""
    return units.range_text(units.lab_range(metric, entry.get("lab_range")))


def value_text(v, metric, entry):
    """A value as the window shows it: a lab as written, any other in the person's units."""
    return lab_text(entry) if is_lab(metric) else units.value_text(metric, entry["value"], v.sys)


def days(v, metric, start=None, end=None):
    """[(day, entry)], oldest first: each day's value Vitruvian counts (§5.3), between `start` and `end` inclusive."""
    out = sorted(v.record.daily(metric).items())
    return [(d, e) for d, e in out if (start is None or d >= start) and (end is None or d <= end)]


def row(v, metric, day, entry, kinds):
    """[date, value, from], with a lab's printed range last when it has one."""
    out = [day.isoformat(), value_text(v, metric, entry), source_word(entry, kinds)]
    if is_lab(metric):
        out.append(lab_range(metric, entry))
    return out


def weeks(v, metric, start=None, end=None):
    """[{week_start, average, low, high, days}] a calendar week (Monday first, as the weekly weight is), oldest first,
    of the days between `start` and `end`; the numbers are canonical, for `week_row` to show."""
    buckets = {}
    for day, entry in days(v, metric, start, end):
        buckets.setdefault(trends.week_start(day), []).append(entry["value"])
    return [
        {"week_start": ws, "average": sum(vals) / len(vals), "low": min(vals), "high": max(vals), "days": len(vals)}
        for ws, vals in sorted(buckets.items())
    ]


def week_row(v, metric, week):
    """[week of, average, lowest, highest, days with a value] in the person's units."""
    shown = [units.value_text(metric, week[k], v.sys) for k in ("average", "low", "high")]
    return [week["week_start"].isoformat(), *shown, week["days"]]


WEEK_COLUMNS = ["week of (Monday)", "average", "lowest", "highest", "days with a value"]


def columns(metric):
    base = ["date", "value", "from"]
    return base + ["the lab's range"] if is_lab(metric) else base


def parse_day(text):
    """A YYYY-MM-DD date, or None."""
    try:
        return dt.date.fromisoformat(str(text))
    except ValueError:
        return None


def entry_day(entry):
    return day_of(entry["date"])
