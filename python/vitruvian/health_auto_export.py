"""Health Auto Export's JSON → index entries through Apple Health's own rules (round 77, D581; round 78).

Health Auto Export, an iPhone app by HealthyApps, writes the Apple Health data a person chooses as one JSON file whose
`data` object holds an array for each kind of data (help.healthyapps.dev, JSON Export Format). Vitruvian reads only
`metrics`, and of them only what it reads from Apple Health's own export. Version 2 either way:
- Summarize Data off (Detailed): each reading by Apple's rules and under Apple's keys, so a reading both exports bring,
  or one file added twice, is one value.
- Summarize Data on (Summary, Quick Export's default, round 78): each day's figure as that day's value, by the same day
  rules (steps the day's total, resting heart rate and HRV the day's mean, a night by the day its sleep ended), under
  keys of its own and marked `summary`: a day several readings made can differ from Apple's, so it never replaces one,
  and two sources of a day follow the record's own rule (record.standing).
Every other array is walked past unread: nothing of it is decoded or kept, and of `workouts` only each workout's field
names are read, to tell Version 1 from Version 2."""

import datetime as dt
import json
import os
import posixpath
import re
import zipfile

from . import apple_health, imports, night_zone, unzip

NAME = "Health Auto Export"
EXPORT = "a Health Auto Export file (JSON)"
VERB = "import-health-auto-export"
SOURCE = "health_auto_export"
# what a failed read asks the person to add again: the file, never a zip
FILE = "file"
# the steps for this export in onboarding and Add a document, in the app's own words (help.healthyapps.dev: Manual
# Export, Pricing, Supported Data): exporting needs its Basic tier after a 7-day trial; Quick Export's Summary, its
# default, first (round 78, item 105a): small, quick, and the only Quick Export that holds sleep (item 107)
TITLE = "iPhone: Health Auto Export (JSON)"
STEPS = [
    "Health Auto Export is a separate iPhone app by HealthyApps. Exporting needs its Basic tier (a one-time purchase) "
    "after the 7-day trial.",
    "In the app: Export → Manual Export. Quick Export, as it opens, is the one to use: JSON, Version 2, Summary. "
    "Choose the dates, then Export.",
    "Only for several blood pressure readings a day, use Advanced instead: Export Format: JSON, Export Version: "
    "Version 2, Summarize Data off, and only the metrics you need. Quick Export's Detailed leaves out sleep and can be "
    "too big to read.",
    "Send the JSON file to this computer. LocalSend works best (here: Super + Ctrl + S → Receive); AirDrop to a Mac, "
    "a cloud drive or a USB drive also works.",
]
# what reaches the record from this export: what Apple Health's own export brings (Definitions)
METRICS = (
    "weight",
    "waist",
    "bp_systolic",
    "bp_diastolic",
    "vo2max",
    "height",
    "resting_hr",
    "hrv_sdnn",
    "steps",
    "sleep_total",
)
# the arrays the docs' File structure lists under `data`
ARRAYS = (
    "metrics",
    "workouts",
    "stateOfMind",
    "medications",
    "symptoms",
    "cycleTracking",
    "ecg",
    "heartRateNotifications",
)
# a file is the app's by its own first bytes, whatever it is named: the `data` object, and in it one of its arrays or
# nothing. The docs name no default file name, and the app lets a person set any prefix
HEAD = 64 * 1024
# the name Quick Export gives its file, its date range's first and last day (the owner's own export, round 78, item
# 102), and a browser's " (1)" for a second copy: Add's list shows it as a health file, its first bytes unread. The name
# alone never makes a file read as the app's: Add and the import go by its bytes (is_export)
FILE_NAME = re.compile(r"HealthAutoExport-\d{4}-\d{2}-\d{2}-\d{4}-\d{2}-\d{2}(?: \(\d+\))?\.json")
OPENS = re.compile(
    rb'\A(?:\xef\xbb\xbf)?\s*\{\s*"data"\s*:\s*\{\s*(?:\}|"(?:' + "|".join(ARRAYS).encode() + rb')"\s*:\s*\[)'
)
# a zip's shallowest this many *.json are the only ones opened, as Apple's export is found (apple_health.PROBED)
PROBED = 8
# the file is read whole into memory, so past this it is refused: a decade of the metrics below, readings and all, is a
# small part of it (help.healthyapps.dev, Large exports: "Select fewer data types", "Shorten the date range")
MAX_BYTES = 256 * 1024**2

# each Apple Health type Vitruvian reads (apple_health.py) by its name in the app's JSON: the app's own name in
# snake_case (help.healthyapps.dev, Health Metrics: "Step Count" becomes "step_count")
EVERY = {"weight_body_mass": "weight", "waist_circumference": "waist", "vo2_max": "vo2max"}
BLOOD_PRESSURE = "blood_pressure"
HEIGHT = "height"
RESTING = "resting_heart_rate"
HRV = ("heart_rate_variability", "heart_rate_variability_sdnn")
STEP_COUNT = "step_count"
SLEEP = "sleep_analysis"
READ = frozenset({*EVERY, BLOOD_PRESSURE, HEIGHT, RESTING, *HRV, STEP_COUNT, SLEEP})
# a blood pressure reading's two values, each Apple's own record
BP_FIELDS = (("bp_systolic", "systolic"), ("bp_diastolic", "diastolic"))
# a sleep segment's `value` (Summarize Data off), as Apple's own stages are read: "Asleep" is a stage with no kind
ASLEEP = frozenset({"Core", "Deep", "REM", "Asleep", "Unspecified"})
SLEEP_KINDS = {**dict.fromkeys(ASLEEP, "asleep"), "In Bed": "in_bed", "Awake": "awake"}
# a day's sleep summary, Summarize Data on: its fields, which a segment never has
SUMMARY = frozenset({"totalSleep", "sleepStart", "sleepEnd", "inBed", "inBedStart", "inBedEnd"})
# what Version 2 requires of a workout (help.healthyapps.dev, Workouts: Required Fields); Version 1's has no id or
# duration
WORKOUT_FIELDS = frozenset({"id", "name", "start", "end", "duration"})
# the readings Vitruvian reads are summarized when every one of a metric's, two or more, falls on an hour, or every one
# at midnight, one or more: the time group's start, as the docs' examples show it ("2024-02-06 00:00:00 -0800"), and a
# day's at 00:00 (Quick Export's Summary, item 102). Height is left out: a person may enter it by hand, on the hour
SUMMARIZED_FROM = 2
CHECKED_ON_HOUR = frozenset(READ - {HEIGHT, SLEEP})
# a summarized file's values are kept under keys of their own (imports.candidates' prefix), never Apple's: a day's
# figure can differ from the day Apple's readings make, and it never replaces one
SUMMARY_KEYS = "hae-day:"
# a day's sleep summary in hours (the docs: `"units": "hr"`), or in minutes
HOURS = frozenset({"hr", "h", "hrs", "hour", "hours"})
MINUTES = frozenset({"min", "mins", "minute", "minutes"})
# a summary grouped by week or more: every day of a step total at least this far from the one before it. A daily
# summary has a step total most days; a week's total read as a day's would be seven days' steps
COARSE_DAYS = 7
# a unit as Apple Health's export spells it, so a reading converts as it does there (apple_health.APPLE_UNITS)
VO2_UNITS = frozenset({"ml/kg·min", "ml/min·kg", "ml/kg/min", "ml/min/kg"})
SPELLED = {"mmhg": "mmHg", "bpm": "count/min", "lbs": "lb"}
PROGRESS_EVERY = 4096

# the refusals, each one plain line naming the setting to use
VERSION_1 = (
    "This file was exported with Version 1. In Health Auto Export, choose Export Version: Version 2, then export again "
    "and add the new file."
)
NOT_VERSION_2 = (
    "Vitruvian can't read this Health Auto Export file: it isn't in Version 2's format. In Health Auto Export, choose "
    "Export Version: Version 2, then export again and add the new file."
)
TOO_LARGE = "This file is too big to read. In Health Auto Export, choose Summary (the default) and export again."
COARSE = (
    "This file adds up readings by week or month. In Health Auto Export, choose Summary in Quick Export, or Time "
    "Grouping: Days, then export again and add the new file."
)


class Refused(Exception):
    """A file of the app's that Vitruvian won't read as it is: the message is the whole line the person reads."""


class Unreadable(Exception):
    """Not the JSON the app writes."""


def refusal(error):
    """The whole line a failed read says, for an error of this reader's own; None for any other (verbs_add)."""
    if isinstance(error, Refused):
        return str(error)
    # what isn't the app's JSON, a number past what a float holds, a nesting past Python's own depth
    if isinstance(error, (Unreadable, ValueError, OverflowError, RecursionError)):
        return NOT_VERSION_2
    return None


# ---- recognizing it -------------------------------------------------------------------------------


def opens_as_export(head):
    return OPENS.match(head) is not None


def named_as_export(name):
    """The name the app gives its file, for Add's list only."""
    return FILE_NAME.fullmatch(name) is not None


def _loose(path):
    """A loose file that opens as the app's JSON, whatever its name."""
    try:
        with open(path, "rb") as f:
            return opens_as_export(f.read(HEAD))
    except OSError:
        return False


def export_member(z):
    """The app's JSON in a zip: the shallowest *.json that opens as one, or None."""
    names = [
        n
        for n in dict.fromkeys(z.namelist())
        if n.lower().endswith(".json") and not n.endswith("/") and not unzip.SKIPPED.search(n)
    ]
    for name in sorted(names, key=lambda n: (n.count("/"), n))[:PROBED]:
        try:
            with z.open(name) as f:
                if opens_as_export(f.read(HEAD)):
                    return name
        except unzip.ZIP_ERRORS:
            continue
    return None


def is_export(path):
    """The app's JSON, loose or in a zip, known by its first bytes."""
    if not os.path.isfile(path):
        return False
    if not zipfile.is_zipfile(path):
        return _loose(path)
    try:
        with zipfile.ZipFile(path) as z:
            return export_member(z) is not None
    except unzip.ZIP_ERRORS:
        return False


def beside(path):
    """What a zip holds besides the app's JSON (a workout's GPX route, another export): named as not added, never
    sent."""
    if not zipfile.is_zipfile(path):
        return []
    try:
        with zipfile.ZipFile(path) as z:
            member = export_member(z)
            files = [i.filename for i in z.infolist() if not i.is_dir() and i.filename != member]
    except unzip.ZIP_ERRORS:
        return []
    return [posixpath.basename(n) for n in files if not unzip.SKIPPED.search(n)][: unzip.MAX_FILES]


# ---- walking the JSON, unread where it isn't read ---------------------------------------------------

WS = re.compile(rb"[ \t\r\n]*")
STRING = re.compile(rb'"[^"\\]*(?:\\.[^"\\]*)*"', re.S)
SCALAR = re.compile(rb"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null")
# a string whole, or a bracket: a value's end is where its brackets close, strings passed whole
TOKEN = re.compile(rb'"[^"\\]*(?:\\.[^"\\]*)*"|[\[\]{}]', re.S)
OPEN, CLOSE = frozenset(b"[{"), frozenset(b"]}")


def value_end(data, at):
    """Where the JSON value starting at `at` ends, found without decoding it: a string or a scalar by its pattern, an
    object or an array where its brackets close."""
    first = data[at : at + 1]
    if first == b'"':
        found = STRING.match(data, at)
    elif first in (b"{", b"["):
        depth = 0
        for found in TOKEN.finditer(data, at):
            char = found.group()[0]
            if char in OPEN:
                depth += 1
            elif char in CLOSE:
                depth -= 1
                if depth == 0:
                    return found.end()
        raise Unreadable("a value that never ends")
    else:
        found = SCALAR.match(data, at)
    if found is None:
        raise Unreadable("not JSON")
    return found.end()


class Walk:
    """A cursor over the file's bytes: an object's names and an array's items one at a time, a value decoded only
    when asked for, any other passed over by where it ends."""

    def __init__(self, data, start=0, end=None):
        self.data = data
        self.at = start
        self.end = len(data) if end is None else end

    def peek(self):
        self.at = WS.match(self.data, self.at, self.end).end()
        return self.data[self.at : self.at + 1] if self.at < self.end else b""

    def take(self, char):
        if self.peek() != char:
            raise Unreadable(f"no {char!r}")
        self.at += 1

    def span(self):
        """(start, end) of the next value, passed over unread."""
        self.peek()
        start = self.at
        self.at = value_end(self.data, start)
        if self.at > self.end:
            raise Unreadable("a value past its own end")
        return start, self.at

    def skip(self):
        self.span()

    def value(self):
        start, end = self.span()
        return json.loads(self.data[start:end])

    def members(self):
        """Each name of the object here, after which the caller takes or passes over its value."""
        self.take(b"{")
        if self.peek() == b"}":
            self.at += 1
            return
        while True:
            if self.peek() != b'"':
                raise Unreadable("a name that isn't a string")
            name = self.value()
            self.take(b":")
            yield name
            more = self.peek()
            self.at += 1
            if more == b"}":
                return
            if more != b",":
                raise Unreadable("no , or }")

    def items(self):
        """Each item of the array here, which the caller takes or passes over."""
        self.take(b"[")
        if self.peek() == b"]":
            self.at += 1
            return
        while True:
            yield
            more = self.peek()
            self.at += 1
            if more == b"]":
                return
            if more != b",":
                raise Unreadable("no , or ]")


# ---- reading it -----------------------------------------------------------------------------------


class Collector(apple_health.Collector):
    """Apple's collector, so its rules hold: each reading kept as Apple's export would keep it, the HRV no Apple Watch
    wrote noted for Review. `summarized`: the file holds Summarize Data's figures, not readings (round 78)."""

    def __init__(self):
        super().__init__()
        self.summarized = False
        # every day a step total is dated, to tell a summary by week or month from one by day
        self.step_days = set()


def apple_unit(text):
    """A unit as Apple Health's export spells it: "ml/(kg·min)" is "mL/min·kg", "bpm" is "count/min"."""
    raw = str(text or "").strip()
    low = re.sub(r"[\s()]", "", raw.lower()).replace("*", "·")
    if low in VO2_UNITS:
        return "mL/min·kg"
    return SPELLED.get(low, raw)


def _stamp(text):
    """A reading's time, "yyyy-MM-dd HH:mm:ss Z" as the docs give it; None for any other."""
    if not isinstance(text, str):
        return None
    try:
        return apple_health.stamp(text)
    except ValueError:
        return None


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value)
    except OverflowError:
        return None


def _on_hour(when):
    return when.minute == 0 and when.second == 0


class Metric:
    """One metric's readings as they are read: how many, how many could be read, how many fall on an hour."""

    def __init__(self, name, unit):
        self.name = name
        self.unit = apple_unit(unit)
        self.count = 0
        self.readable = 0
        self.on_hour = 0
        self.at_midnight = 0

    def check(self, col):
        """Refuses a metric none of whose readings reads as Version 2's; notes a file whose readings are summaries."""
        if self.count and not self.readable:
            raise Refused(NOT_VERSION_2)
        if self.name not in CHECKED_ON_HOUR or not self.readable:
            return
        if self.at_midnight == self.readable or (self.readable >= SUMMARIZED_FROM and self.on_hour == self.readable):
            col.summarized = True


def _quantity(col, stats, metric, point):
    """One reading of a metric with a `qty`, or a blood pressure's two values, each counted as Apple's export counts
    its record (apple_health.Collector.record)."""
    fields = BP_FIELDS if metric.name == BLOOD_PRESSURE else ((metric.name, "qty"),)
    start = _stamp(point.get("date"))
    if start is None:
        stats.skip("no start date", len(fields))
        return
    values = [(name, _number(point.get(field))) for name, field in fields]
    if any(value is not None for _, value in values):
        metric.readable += 1
        metric.on_hour += _on_hour(start)
        metric.at_midnight += _on_hour(start) and start.hour == 0
        if metric.name == STEP_COUNT:
            col.step_days.add(start.date())
    if col.on_export_day(start.date()):
        stats.skip("export day", len(fields))
        return
    source = imports.source_name(point.get("source"))
    for name, value in values:
        if value is None:
            stats.skip("not a number")
        else:
            _kept(col, name, start, value, metric.unit, source)


def _kept(col, name, start, value, unit, source):
    if name in ("bp_systolic", "bp_diastolic"):
        col.add_every(name, start, value, unit, source)
    elif name in EVERY:
        col.add_every(EVERY[name], start, value, unit, source)
    elif name == HEIGHT:
        col.add_height(start, value, unit, source)
    elif name == RESTING:
        col.add_resting(start.date(), source, value, unit)
    elif name in HRV:
        # an Apple Watch's HRV is SDNN for sure, by its name; any other app's waits in Review (apple_health, round 29).
        # The app gives no device, so a watch renamed without "Apple Watch" waits too
        if not apple_health.is_watch(source, ""):
            col.not_watch.add(source)
        col.add_hrv("hrv_sdnn", start.date(), source, value, unit)
    elif name == STEP_COUNT:
        col.add_steps(start.date(), source, value)


def _sleep(col, stats, metric, point):
    """One sleep segment, Summarize Data off: a stage, awake or in bed, joining its night (apple_health._sleep); or a
    day's summary, Summarize Data on."""
    if point.keys() & SUMMARY and "value" not in point:
        _sleep_summary(col, stats, metric, point)
        return
    start = _stamp(point.get("startDate", point.get("start", point.get("date"))))
    if start is None:
        stats.skip("no start date")
        return
    value = point.get("value")
    if not isinstance(value, str):
        return
    metric.readable += 1
    kind = SLEEP_KINDS.get(value)
    if kind is None:
        return
    end = _stamp(point.get("endDate", point.get("end")))
    if end is None:
        stats.skip("no end date")
        return
    col.add_sleep_record(imports.source_name(point.get("source")), start, end, kind)


def _amount(value):
    """A summary's number of hours or minutes; 0 for none, or for one that isn't a number of them."""
    number = _number(value)
    return number if number is not None and 0 < number < float("inf") else 0


def _minutes_in(unit):
    """Minutes in one of a sleep summary's units; None for a unit it doesn't name."""
    low = str(unit or "").strip().lower()
    if low in HOURS:
        return 60
    return 1 if low in MINUTES else None


def _sleep_summary(col, stats, metric, point):
    """A day's sleep, Summarize Data on (round 78): the night's time asleep (`totalSleep`, else its stages added), else
    its time in bed, dated as Apple's nights are: "a session counts on the day its last record ends"
    (imports.Collector.close_sleep), here the day its sleep ended, in the zone it ended in (D452)."""
    col.summarized = True
    asleep = _amount(point.get("totalSleep")) or sum(_amount(point.get(k)) for k in ("asleep", "core", "deep", "rem"))
    staged = asleep > 0
    ends = ("sleepEnd", "inBedEnd", "date") if staged else ("inBedEnd", "sleepEnd", "date")
    end = next((when for when in (_stamp(point.get(k)) for k in ends) if when is not None), None)
    if end is None:
        stats.skip("no end date")
        return
    metric.readable += 1
    per = _minutes_in(metric.unit)
    if per is None:
        stats.skip(f"unit {metric.unit}")
        return
    minutes = (asleep if staged else _amount(point.get("inBed"))) * per
    if minutes <= 0:
        return
    if col.on_export_day(end.date()):
        stats.skip("export day")
        return
    col.add_sleep(end.date(), imports.source_name(point.get("source")), minutes, staged, night_zone.kept(end))


def _metric(data, span, metric, col, stats, progress):
    """A metric's readings, one at a time."""
    read = _sleep if metric.name == SLEEP else _quantity
    walk = Walk(data, *span)
    for _ in walk.items():
        point = walk.value()
        metric.count += 1
        if isinstance(point, dict):
            read(col, stats, metric, point)
        if metric.count % PROGRESS_EVERY == 0:
            progress(walk.at)
    metric.check(col)


def _version(value):
    """A version the file names, should a later one name it: only Version 2 is read."""
    if value not in (2, "2", 2.0):
        raise Refused(NOT_VERSION_2)


def _metrics(walk, col, stats, progress):
    if walk.peek() != b"[":
        raise Unreadable("metrics isn't an array")
    for _ in walk.items():
        name, unit, points = None, None, None
        for field in walk.members():
            if field == "name":
                name = walk.value()
            elif field == "units":
                unit = walk.span()
            elif field == "data":
                points = walk.span()
            else:
                walk.skip()
        # a name that isn't text is no metric Vitruvian reads: passed over, as any other is
        if not isinstance(name, str) or name not in READ:
            continue
        if points is None or walk.data[points[0] : points[0] + 1] != b"[":
            raise Refused(NOT_VERSION_2)
        said = json.loads(walk.data[unit[0] : unit[1]]) if unit else ""
        _metric(walk.data, points, Metric(name, said), col, stats, progress)
        progress(walk.at)


def _workouts(walk):
    """Each workout's field names, its values passed over unread: Version 2 requires an id and a duration."""
    if walk.peek() != b"[":
        raise Unreadable("workouts isn't an array")
    for _ in walk.items():
        fields = set()
        for field in walk.members():
            fields.add(field)
            walk.skip()
        if not WORKOUT_FIELDS <= fields:
            raise Refused(VERSION_1)


def _data(walk, col, stats, progress):
    if walk.peek() != b"{":
        raise Unreadable("data isn't an object")
    for field in walk.members():
        if field == "metrics":
            _metrics(walk, col, stats, progress)
        elif field == "workouts":
            _workouts(walk)
        elif field == "version":
            _version(walk.value())
        else:
            # stateOfMind, medications, symptoms, cycleTracking, ecg, heartRateNotifications, and any array the app
            # adds later: passed over unread
            walk.skip()


def read(data, col, stats, on_progress=None):
    """The file's bytes into `col`: Refused, or Unreadable for what isn't the app's JSON."""
    total = max(len(data), 1)

    def progress(at):
        if on_progress:
            on_progress(min(at / total, 0.99))

    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    walk = Walk(data)
    found = False
    for field in walk.members():
        if field == "data":
            found = True
            _data(walk, col, stats, progress)
        elif field == "version":
            _version(walk.value())
        else:
            walk.skip()
    if not found or walk.peek():
        raise Unreadable("no data, or more after it")
    if col.summarized and _by_week_or_more(col.step_days):
        raise Refused(COARSE)


def _by_week_or_more(days):
    """Every step total a week or more after the one before it, two or more of them: a summary by week or month."""
    ordered = sorted(days)
    gaps = [(b - a).days for a, b in zip(ordered, ordered[1:], strict=False)]
    return bool(gaps) and min(gaps) >= COARSE_DAYS


def _contents(path):
    """(the JSON's bytes, the day it was made): a zip's entry time, or a loose file's own; refused past MAX_BYTES."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            member = export_member(z)
            if member is None:
                raise Unreadable("no Health Auto Export file")
            info = z.getinfo(member)
            # any zip's bomb rule (D239), and the size cap before a byte is read
            if info.file_size > MAX_BYTES:
                raise Refused(TOO_LARGE)
            if info.file_size > unzip.CHUNK and info.file_size > unzip.MAX_RATIO * max(info.compress_size, 1):
                raise Refused(TOO_LARGE)
            with z.open(info) as f:
                data = f.read(MAX_BYTES + 1)
            made = imports.entry_day(info)
    else:
        if os.path.getsize(path) > MAX_BYTES:
            raise Refused(TOO_LARGE)
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)
        made = dt.date.fromtimestamp(os.path.getmtime(path))
    if len(data) > MAX_BYTES:
        raise Refused(TOO_LARGE)
    return data, made


def parse(path, on_progress=None, store=None):
    """Reads the file, loose or in a zip; (Collector, Stats). It unpacks nothing to disk, so `store` goes unused. The
    day it was made is partial, as an Apple export's own day is: it is skipped."""
    col, stats = Collector(), imports.Stats()
    data, col.export_day = _contents(path)
    read(data, col, stats, on_progress)
    return col, stats


def entries(col, stats, existing_keys, now, height_cm=None):
    """The index entries this file adds or supersedes, by Apple's rules: under Apple's keys, or a summarized file's
    under its own, each marked `summary` (round 78)."""
    prefix = SUMMARY_KEYS if col.summarized else ""
    out = apple_health.entries(col, stats, existing_keys, now, height_cm, SOURCE, prefix)
    if col.summarized:
        for e in out:
            e["summary"] = True
    return out


def held(col, new):
    """The entries that wait in Review: HRV no Apple Watch wrote (round 29)."""
    return apple_health.held(col, new)
