"""WHOOP's data export → index entries through the shared import rules (round 26, D238).

The zip holds four CSV files, one row per cycle, sleep, workout or journal answer, each with its cycle's own time
zone. Vitruvian reads only what it tracks: resting heart rate and HRV (WHOOP's is RMSSD) from
physiological_cycles.csv, and time asleep from sleeps.csv, naps left out. workouts.csv and journal_entries.csv are
never read. A cycle's recovery is read in the sleep that starts it, so a day's values are dated by that sleep's wake,
in the cycle's own zone."""

import csv
import datetime as dt
import os
import posixpath
import re
import zipfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import imports, night_zone, unzip

NAME = "WHOOP"
EXPORT = "a WHOOP export"
VERB = "import-whoop"
SOURCE = "whoop"
# its keys in their own namespace, so WHOOP, Apple and Health Connect never supersede each other
PREFIX = "whoop|"
DEVICE = "WHOOP"
# the steps for this export in onboarding and Add a document (round 28): the owner's path in his own app
# (2026-11-12), and the delivery as WHOOP's own Locker article, fitiq.io's 2026 guide and his own export have it
TITLE = "WHOOP: data export (the zip WHOOP emails you)"
STEPS = [
    "WHOOP app → Settings → App Settings → Data Export → Create Export.",
    "WHOOP emails you a link to a zip, usually within an hour (up to 24 h). Add that zip as it is.",
]
LAST = {
    "add": "Drop the zip on this window, or Add it from the list below.",
    "onboarding": "Drop the zip on this window, or pick it from Downloads below.",
}
CYCLES = "physiological_cycles.csv"
SLEEPS = "sleeps.csv"
ZONE = "Cycle timezone"
WAKE = "Wake onset"
RHR = "Resting heart rate (bpm)"
HRV = "Heart rate variability (ms)"
ASLEEP = "Asleep duration (min)"
NAP = "Nap"
# what each file must carry to be read: WHOOP's own column names (a real export's headers)
NEEDED = {CYCLES: ("Cycle start time", ZONE, WAKE, RHR, HRV), SLEEPS: ("Cycle start time", ZONE, WAKE, ASLEEP, NAP)}
# what reaches the record from this export (Definitions)
METRICS = ("resting_hr", "hrv_rmssd", "sleep_total")
# a row longer than this is not one of WHOOP's: it is skipped, and memory stays flat
MAX_ROW = 64 * 1024
OFFSET = re.compile(r"^(?:UTC|GMT)?\s*([+-])(\d{1,2})(?::?(\d{2}))?$", re.IGNORECASE)
MAX_OFFSET = dt.timedelta(hours=14)


# WHOOP's own files: a zip that holds them is WHOOP's, and never goes to the agent, read or not (round 30, M12)
OWN_FILES = (CYCLES, SLEEPS, "journal_entries.csv", "workouts.csv")


def members(z):
    """{file name: ZipInfo} for the two files read, the shallowest of each at any depth (round 30, M12: two folders
    down, the export went to the agent whole)."""
    out = {}
    for info in sorted(z.infolist(), key=lambda i: i.filename.count("/")):
        base = posixpath.basename(info.filename)
        if not info.is_dir() and base in NEEDED and base not in out:
            out[base] = info
    return out


# a file is WHOOP's by its name, or by WHOOP's own header however it is named (round 33, M13: a loose
# journal_entries.csv, and the four files dropped together, went to the agent): every file of WHOOP's export starts
# "Cycle start time,Cycle end time,Cycle timezone". A cycle's start first, or its time zone anywhere; another app's
# training log with a "Cycle start" column further in is no WHOOP file (round 38, D1-11)
OWN_HEADER = re.compile(rb'^(?:\xef\xbb\xbf)?\s*"?cycle (?:start|end)(?: time)?\b|\bcycle timezone\b', re.IGNORECASE)
OWN_WHY = "one of WHOOP's own files: add the whole WHOOP export zip, which Vitruvian reads itself"


# a name no other app's export uses; "workouts.csv", "sleeps.csv" and "journal_entries.csv" are any app's names, so
# those are WHOOP's by WHOOP's header only (round 35, D2-6: another app's workouts.csv refused a zip of lab reports)
OWN_BY_NAME = (CYCLES,)


def is_own(path):
    """A loose file of WHOOP's export: physiological_cycles.csv, or a CSV whose first line is WHOOP's header."""
    name = os.path.basename(path)
    if name in OWN_BY_NAME:
        return True
    if not name.lower().endswith(".csv"):
        return False
    try:
        with open(path, "rb") as f:
            return bool(OWN_HEADER.search(f.readline(4096)))
    except OSError:
        return False


def _own_member(z, info):
    """A zip's file of WHOOP's export, as `is_own` reads a loose one."""
    name = posixpath.basename(info.filename)
    if name in OWN_BY_NAME:
        return True
    if name not in OWN_FILES:
        return False
    try:
        with z.open(info) as f:
            return bool(OWN_HEADER.search(f.readline(4096)))
    except unzip.ZIP_ERRORS:
        # unreadable, as an encrypted file is: by its name, the safe way (never sent)
        return True


def beside(path):
    """What a WHOOP zip holds besides WHOOP's own files: named as not added, never sent (round 40, D1-3: a lab report
    zipped with the export went without a word)."""
    try:
        with zipfile.ZipFile(path) as z:
            files = [i.filename for i in z.infolist() if not i.is_dir()]
    except unzip.ZIP_ERRORS:
        return []
    others = [n for n in files if posixpath.basename(n) not in OWN_FILES and not unzip.SKIPPED.search(n)]
    return [posixpath.basename(n) for n in others][: unzip.MAX_FILES]


def looks_like(path):
    """A zip that holds WHOOP's own files, read or not: one Vitruvian can't read is refused, never unpacked."""
    try:
        with zipfile.ZipFile(path) as z:
            return any(_own_member(z, i) for i in z.infolist() if not i.is_dir())
    except unzip.ZIP_ERRORS:
        return False


def _rows(z, info, stats):
    """The file's rows as {column: text}, one bounded line at a time; a row too long is skipped and counted."""
    with z.open(info) as raw:
        header = None
        while True:
            line = raw.readline(MAX_ROW)
            if not line:
                return
            if not line.endswith(b"\n") and len(line) >= MAX_ROW:
                stats.skip("row too long")
                while line and not line.endswith(b"\n"):
                    line = raw.readline(MAX_ROW)
                continue
            text = line.decode("utf-8-sig" if header is None else "utf-8", errors="replace")
            try:
                cells = next(csv.reader([text]), [])
            except csv.Error:
                # one row with a bare carriage return in it is skipped, never the whole export (round 40, D2-6)
                stats.skip("row unreadable")
                continue
            if header is None:
                header = [c.strip() for c in cells]
                continue
            if cells:
                yield dict(zip(header, cells, strict=False))


def _header(z, info):
    with z.open(info) as raw:
        line = raw.readline(MAX_ROW).decode("utf-8-sig", errors="replace")
    return {c.strip() for c in next(csv.reader([line]), [])}


def is_export(path):
    """Recognized by content: physiological_cycles.csv or sleeps.csv carrying WHOOP's own columns."""
    try:
        with zipfile.ZipFile(path) as z:
            found = members(z)
            return any(set(NEEDED[name]) <= _header(z, info) for name, info in found.items())
    except (*unzip.ZIP_ERRORS, csv.Error):
        return False


def zone(text):
    """A cycle's zone: "UTC-05:00", "-05:00", "UTC-5", "UTC" or a zone name; None when it is none of these."""
    t = (text or "").strip()
    if t.upper() in ("UTC", "GMT", "Z"):
        return dt.UTC
    m = OFFSET.match(t)
    if m:
        offset = dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
        if offset > MAX_OFFSET:
            return None
        return dt.timezone(-offset if m.group(1) == "-" else offset)
    try:
        return ZoneInfo(t) if t else None
    except (ZoneInfoNotFoundError, ValueError):
        return None


def when(text, tz):
    """A time in the cycle's zone: a time with no offset is the cycle's local time; one with an offset is moved into
    the cycle's zone."""
    t = (text or "").strip()
    if not t:
        return None
    try:
        stamp = dt.datetime.fromisoformat(t)
        return stamp.replace(tzinfo=tz) if stamp.tzinfo is None else stamp.astimezone(tz)
    except (ValueError, OverflowError):
        # year 1 moved into a zone behind UTC is no time: one bad row, never the whole export (round 35, D1-7)
        return None


def _number(text):
    try:
        return float((text or "").strip())
    except ValueError:
        return None


def _wake(col, stats, row):
    """The row's sleep's wake, in its cycle's own zone: its day is the row's; None (counted) without one or on the
    export day."""
    tz = zone(row.get(ZONE))
    if tz is None:
        stats.skip("no time zone")
        return None
    wake = when(row.get(WAKE), tz)
    if wake is None:
        stats.skip("no time")
        return None
    if col.on_export_day(wake.date()):
        stats.skip("export day")
        return None
    return wake


def _cycle(col, stats, row):
    rhr, hrv = _number(row.get(RHR)), _number(row.get(HRV))
    if rhr is None and hrv is None:
        return
    wake = _wake(col, stats, row)
    if wake is None:
        return
    day, offset = wake.date(), night_zone.kept(wake)
    if rhr is not None:
        col.add_resting(day, DEVICE, rhr, "bpm")
        col.add_woke("resting_hr", day, DEVICE, offset)
    if hrv is not None:
        col.add_hrv("hrv_rmssd", day, DEVICE, hrv, "ms")
        col.add_woke("hrv_rmssd", day, DEVICE, offset)


def _sleep(col, stats, row):
    if (row.get(NAP) or "").strip().lower() in ("true", "yes", "1"):
        stats.skip("nap")
        return
    minutes = _number(row.get(ASLEEP))
    if minutes is None:
        return
    wake = _wake(col, stats, row)
    if wake is not None:
        col.add_sleep(wake.date(), DEVICE, minutes, True, night_zone.kept(wake))


def export_day(found):
    """The newest file's time in the zip: the phone's local time when the export was made."""
    days = []
    for info in found.values():
        try:
            made = dt.date(*info.date_time[:3])
        except ValueError:
            continue
        if made.year >= 2000:
            days.append(made)
    return max(days) if days else None


def parse(path, on_progress=None, store=None):
    """Reads the two files row by row; returns (Collector, Stats). It unpacks nothing, so `store` goes unused."""
    col, stats = imports.Collector(), imports.Stats()
    with zipfile.ZipFile(path) as z:
        found = members(z)
        col.export_day = export_day(found)
        readers = [(found[name], read) for name, read in ((CYCLES, _cycle), (SLEEPS, _sleep)) if name in found]
        for n, (info, read) in enumerate(readers, 1):
            if not set(NEEDED[posixpath.basename(info.filename)]) <= _header(z, info):
                continue
            for row in _rows(z, info, stats):
                read(col, stats, row)
            if on_progress:
                on_progress(min(n / len(readers), 0.99))
    return col, stats


def entries(col, stats, existing_keys, now, height_cm=None):
    """The index entries this export adds or supersedes."""
    cands = imports.candidates(col, stats, {}, PREFIX)
    return imports.to_entries(cands, existing_keys, now, stats, SOURCE, height_cm, imports.night_zones(col))
