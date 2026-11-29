"""Android Health Connect.zip → index entries through the shared import rules (D140).

The format, from AOSP packages/modules/HealthFitness: one zip entry, health_connect_export.db,
a copy of the Health Connect database; times are UTC epoch ms with each row's own zone offset
in seconds; weight is stored in grams, height in meters."""

import datetime as dt
import math
import os
import pathlib
import posixpath
import shutil
import sqlite3
import tempfile
import zipfile

from . import imports, night_zone, unzip

# On since D198: an export Health Connect made itself imported cleanly, which closed the D140 gate.
# Add reaches the importer through it, and tools/release.sh reads this line.
ENABLED = True
NAME = "Health Connect"
EXPORT = "a Health Connect export (Health Connect.zip)"
VERB = "import-health-connect"
# the steps for this export in onboarding and Add a document (D146, D186), in Google's own menu names
# (support.google.com/android/answer/15323271, Android 14 and later), as Android 17 shows them (D198):
# the export goes to a cloud drive app, never to the phone itself
TITLE = "Android: Health Connect export (Health Connect.zip)"
STEPS = [
    'On the phone: Settings → search "Health Connect" → Manage data → Backup and restore → Scheduled export. '
    "Choose Daily, Weekly or Monthly, then Next.",
    "Pick a cloud drive app and a folder in it, then Save. Android saves Health Connect.zip there on that "
    "schedule, while the phone is charging and idle.",
    "Send Health Connect.zip to this computer: download it here from the cloud drive, or download it to the "
    "phone and send it with LocalSend (here: Super + Ctrl + S → Receive). A USB cable also works.",
]
LAST = {
    "add": "Drop Health Connect.zip on this window, or Add it from the list below.",
    "onboarding": "Drop Health Connect.zip on this window, or pick it from Downloads below.",
}
SOURCE = "health_connect"
# Apple's keys (D36) in their own namespace, so the two exports never supersede each other
PREFIX = "health_connect|"
MEMBER = "health_connect_export.db"
SQLITE_HEADER = b"SQLite format 3\x00"
# the database is unpacked to be read: past this it is refused (round 26, review D7)
MAX_DB = 4 * 1024**3
# a row of a real table takes at least this many bytes of the file: a cell's 2-byte pointer, its sizes, its id and a
# type byte for each of three or more columns. A database whose tables list more rows than its bytes can hold reuses its
# own pages, a way to read a 10 KB zip as gigabytes of rows (round 38, M14); it is refused before a row is read
MIN_ROW_BYTES = 8
ROWS_PAST = "its database lists more rows than it can hold"
PACKED_PAST = "its database unpacks to far more than the zip holds"
# what is kept while the export is read, past which a row is counted, never kept (round 38, D2-3: 3,000,000 apps or
# stages took 360 MB and 831 MB): a phone lists the few dozen apps that write to Health Connect, and a decade of nights
# holds about 150,000 stages
MAX_APPS = 1_000
# SleepSessionRecord stage types: 2 sleeping, 4 light, 5 deep, 6 REM
ASLEEP_STAGES = (2, 4, 5, 6)
GRAMS_PER_KG = 1000.0
INSTANT = ("time", "zone_offset", "app_info_id")
INTERVAL = ("start_time", "start_zone_offset", "end_time", "end_zone_offset", "app_info_id")
# one-moment tables: (table, value column, metric, unit the value is read in)
INSTANTS = (
    ("weight_record_table", "weight", "weight", "kg"),
    ("vo2_max_record_table", "vo2_milliliters_per_minute_kilogram", "vo2max", "mL/kg/min"),
    ("height_record_table", "height", "height", "m"),
    ("resting_heart_rate_record_table", "beats_per_minute", "resting_hr", "bpm"),
    ("heart_rate_variability_rmssd_record_table", "heart_rate_variability_millis", "hrv_rmssd", "ms"),
)
NEEDED = {
    "application_info_table": ("row_id", "package_name", "app_name"),
    **{table: (*INSTANT, column) for table, column, _metric, _unit in INSTANTS},
    "blood_pressure_record_table": (*INSTANT, "systolic", "diastolic"),
    "steps_record_table": (*INTERVAL, "count"),
    "sleep_session_record_table": ("row_id", *INTERVAL),
    "sleep_stages_table": ("parent_key", "stage_start_time", "stage_end_time", "stage_type"),
}
# what reaches the record from this export (Definitions)
METRICS = (
    "weight",
    "bp_systolic",
    "bp_diastolic",
    "resting_hr",
    "steps",
    "sleep_total",
    "vo2max",
    "height",
    "hrv_rmssd",
)
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)


class NotAnExport(Exception):
    """A zip that looked like an export but is not one this importer can read."""


def export_member(z):
    """health_connect_export.db wherever it sits, the shallowest: at the root, in a folder, or zipped again on a Mac
    with its __MACOSX entries (round 40, D1-4: only a zip of that one file was read, and the rest were told "nothing
    Vitruvian tracks"); None when there is none."""
    found = [
        i
        for i in z.infolist()
        if not i.is_dir() and posixpath.basename(i.filename) == MEMBER and not unzip.SKIPPED.search(i.filename)
    ]
    return min(found, key=lambda i: (i.filename.count("/"), i.filename)) if found else None


def is_export(path):
    """health_connect_export.db, and it starts as an SQLite file: checked without unpacking."""
    try:
        with zipfile.ZipFile(path) as z:
            info = export_member(z)
            if info is None:
                return False
            with z.open(info) as f:
                return f.read(len(SQLITE_HEADER)) == SQLITE_HEADER
    except unzip.ZIP_ERRORS:
        return False


def beside(path):
    """What the zip holds besides the database: named as not added, never sent."""
    try:
        with zipfile.ZipFile(path) as z:
            info = export_member(z)
            files = [i.filename for i in z.infolist() if not i.is_dir() and i is not info]
    except unzip.ZIP_ERRORS:
        return []
    return [posixpath.basename(n) for n in files if not unzip.SKIPPED.search(n)][: unzip.MAX_FILES]


class Tables:
    """The export's tables this importer reads. A phone may leave out the table of a kind it never
    recorded: that kind reads as no rows. A table whose layout changed is not read; its rows are
    skipped under the first column it lacks, and the rest of the export imports (D197)."""

    def __init__(self, db, stats, db_bytes):
        self.db = db
        self.readable = set()
        # a plain table only: a virtual one (FTS5) is parsed in its shadow tables, a way into SQLite no export uses
        # (round 30, D1-15). SQLite's own kind for each, never the schema's text, which a second space passed (round 38,
        # D2-7)
        present = {name for (_schema, name, kind, *_rest) in db.execute("PRAGMA main.table_list") if kind == "table"}
        if not present & set(NEEDED):
            raise NotAnExport("no Health Connect table")
        for table in sorted(present & set(NEEDED)):
            self._check(table, stats, db_bytes)
        self._bounded(db_bytes)

    def _bounded(self, db_bytes):
        """Refuses a database whose tables list more rows than its bytes can hold, counting no further than that."""
        room = db_bytes // MIN_ROW_BYTES
        for table in sorted(self.readable):
            (count,) = self.db.execute(f"SELECT COUNT(*) FROM (SELECT 1 FROM {table} LIMIT {room + 1})").fetchone()
            room -= count
            if room < 0:
                raise NotAnExport(ROWS_PAST)

    def _check(self, table, stats, db_bytes):
        have = {row[1] for row in self.db.execute(f"PRAGMA table_info({table})")}
        lacking = [c for c in NEEDED[table] if c not in have]
        if not lacking:
            self.readable.add(table)
            return
        # a table it skips is counted within the file's own bytes too: counted whole, an 18 KB export whose table
        # lacked a column ran at full CPU for as long as SQLite took (round 40, M20)
        room = db_bytes // MIN_ROW_BYTES
        (count,) = self.db.execute(f"SELECT COUNT(*) FROM (SELECT 1 FROM {table} LIMIT {room + 1})").fetchone()
        if count > room:
            raise NotAnExport(ROWS_PAST)
        stats.skip(f"no {table}.{lacking[0]}", count)

    def rows(self, table, columns=None):
        """The table's rows, the columns in NEEDED's order unless named; none when it is not read."""
        if table not in self.readable:
            return []
        names = ", ".join(_bounded_cell(c) for c in columns or NEEDED[table])
        return self.db.execute(f"SELECT {names} FROM {table}")


# no name or number an export holds needs more: a 990 MB app name took 4.75 GB to read (round 40, D2-5)
MAX_CELL = 4096


def _bounded_cell(column):
    """A column as read: a cell over MAX_CELL bytes reads as nothing. octet_length is told the size without reading the
    cell (SQLite 3.43); before it, the first MAX_CELL characters only."""
    if sqlite3.sqlite_version_info >= (3, 43):
        return f"CASE WHEN octet_length({column}) > {MAX_CELL} THEN NULL ELSE {column} END"
    return f"CASE WHEN typeof({column}) IN ('text', 'blob') THEN substr({column}, 1, {MAX_CELL}) ELSE {column} END"


def stamp(ms, offset_s):
    """Epoch ms and the row's own offset → an aware datetime in the phone's local time; None when either is missing
    or can't be a time (an offset of a day or more, review D8)."""
    if ms is None or offset_s is None:
        return None
    try:
        zone = dt.timezone(dt.timedelta(seconds=offset_s))
        return (EPOCH + dt.timedelta(milliseconds=ms)).astimezone(zone)
    except (ValueError, OverflowError, TypeError):
        return None


def export_day(info):
    """The zip entry's time: the phone's local time when the export was made."""
    try:
        made = dt.date(*info.date_time[:3])
    except ValueError:
        return None
    return made if made.year >= 2000 else None


def parse(path, on_progress=None, store=None):
    """Unpacks the database into a scratch folder in the data folder's unpacked/ (swept even after a killed import),
    within a size cap, and reads it read-only; (Collector, Stats)."""
    col, stats = imports.Collector(), imports.Stats()
    parent = store.p(unzip.FOLDER) if store is not None else tempfile.gettempdir()
    with zipfile.ZipFile(path) as z:
        info = export_member(z)
        if info is None:
            raise NotAnExport("no Health Connect database")
        if info.file_size > MAX_DB:
            raise NotAnExport(f"its database is larger than {MAX_DB // 1024**3} GB")
        # any zip's bomb rule (D239): a header and zeros wrote 1.5 GB from 1.5 MB before it was refused (round 38, D2-3)
        if info.file_size > unzip.CHUNK and info.file_size > unzip.MAX_RATIO * max(info.compress_size, 1):
            raise NotAnExport(PACKED_PAST)
        col.export_day = export_day(info)
        os.makedirs(parent, mode=0o700, exist_ok=True)
        folder = tempfile.mkdtemp(prefix=unzip.PREFIX, dir=parent)
        try:
            db_path = os.path.join(folder, MEMBER)
            # its own name in the folder, whatever folder the zip kept it in
            with z.open(info) as src, open(db_path, "xb") as dst:
                shutil.copyfileobj(src, dst, unzip.CHUNK)
            _open(db_path, col, stats, on_progress)
        finally:
            unzip.tidy(folder, parent)
    return col, stats


def _open(db_path, col, stats, on_progress):
    uri = pathlib.Path(db_path).as_uri() + "?mode=ro&immutable=1"
    db = sqlite3.connect(uri, uri=True)
    # the settings SQLite gives a file it can't trust: no schema-defined function runs, no shadow table is written
    db.execute("PRAGMA trusted_schema = OFF")
    if hasattr(db, "setconfig"):
        db.setconfig(sqlite3.SQLITE_DBCONFIG_DEFENSIVE, True)
    try:
        _read(db, col, stats, on_progress, os.path.getsize(db_path))
    except sqlite3.DatabaseError as e:
        raise NotAnExport(f"the database could not be read ({e.__class__.__name__})") from e
    finally:
        db.close()


def _read(db, col, stats, on_progress, db_bytes):
    tables = Tables(db, stats, db_bytes)
    apps = _apps(tables, col)
    readers = (_instants, _blood_pressure, _steps, _sleep)
    for n, read in enumerate(readers, 1):
        read(tables, col, stats, apps)
        if on_progress:
            on_progress(min(n / len(readers), 0.99))


def _apps(tables, col):
    """Each app's name by its row id, the first MAX_APPS of them; a row of an app past them reads with no source."""
    apps = {}
    for row_id, package, name in tables.rows("application_info_table"):
        if len(apps) >= MAX_APPS:
            col.too_many += 1
            continue
        apps[row_id] = imports.source_name(name or package)
    return apps


def _when(col, stats, ms, offset_s):
    """The row's local datetime, or None (counted) when it has none, one that can't be a time, or is on the export
    day. One bad row is skipped, never the whole export (review D8)."""
    when = stamp(ms, offset_s)
    if when is None:
        stats.skip("no time" if ms is None or offset_s is None else "a bad time zone")
        return None
    if col.on_export_day(when.date()):
        stats.skip("export day")
        return None
    return when


def _number(stats, value):
    """The cell as a number, or None (counted): text or a blob in a value cell is one bad row, never the whole export
    (round 35, D1-7)."""
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        stats.skip("not a number")
        return None


def _is_time(ms):
    """An epoch time in ms: a number, never text, a blob or NULL (round 35, D1-7)."""
    return isinstance(ms, (int, float)) and not isinstance(ms, bool) and math.isfinite(ms)


def _instants(tables, col, stats, apps):
    for table, column, metric, unit in INSTANTS:
        for ms, offset_s, app, raw in tables.rows(table, (*INSTANT, column)):
            when = _when(col, stats, ms, offset_s)
            value = _number(stats, raw) if when else None
            if value is None:
                continue
            _instant(col, metric, when, value, unit, apps.get(app, ""))


def _instant(col, metric, when, value, unit, source):
    if metric == "weight":
        col.add_every("weight", when, value / GRAMS_PER_KG, unit, source)
    elif metric == "height":
        col.add_height(when, value, unit, source)
    elif metric == "resting_hr":
        col.add_resting(when.date(), source, value, unit)
    elif metric == "hrv_rmssd":
        col.add_hrv(metric, when.date(), source, value, unit)
    else:
        col.add_every(metric, when, value, unit, source)


def _blood_pressure(tables, col, stats, apps):
    for ms, offset_s, app, systolic, diastolic in tables.rows("blood_pressure_record_table"):
        when = _when(col, stats, ms, offset_s)
        if when is None:
            continue
        for metric, raw in (("bp_systolic", systolic), ("bp_diastolic", diastolic)):
            value = _number(stats, raw)
            if value is not None:
                col.add_every(metric, when, value, "mmHg", apps.get(app, ""))


def _steps(tables, col, stats, apps):
    for start_ms, start_off, _end_ms, _end_off, app, count in tables.rows("steps_record_table"):
        start = _when(col, stats, start_ms, start_off)
        value = _number(stats, count) if start else None
        if value is not None:
            col.add_steps(start.date(), apps.get(app, ""), value)


def _sleep(tables, col, stats, apps):
    """Each session: its asleep stages when it has stages, else the whole session (D140)."""
    stages = {}
    kept = 0
    for parent, start_ms, end_ms, kind in tables.rows("sleep_stages_table"):
        if kept >= imports.MAX_SLEEP_RECORDS:
            col.too_many += 1
            continue
        stages.setdefault(parent, []).append((start_ms, end_ms, kind))
        kept += 1
    for row_id, start_ms, _start_off, end_ms, end_off, app in tables.rows("sleep_session_record_table"):
        if not _is_time(start_ms) or not _is_time(end_ms):
            stats.skip("no time")
            continue
        end = _when(col, stats, end_ms, end_off)
        if end is None:
            continue
        staged = row_id in stages
        if staged:
            # the time the stages cover, an overlap once (round 33, A-5); a stage with no time is left out, counted
            timed = [(s, e, kind) for s, e, kind in stages[row_id] if _is_time(s) and _is_time(e)]
            stats.skip("no time", len(stages[row_id]) - len(timed))
            spans = [(s, e) for s, e, kind in timed if kind in ASLEEP_STAGES]
            asleep_ms = imports.covered(spans) if spans else 0
        else:
            asleep_ms = end_ms - start_ms
        col.add_sleep(end.date(), apps.get(app, ""), asleep_ms / 60000, staged, night_zone.kept(end))


def entries(col, stats, existing_keys, now, height_cm=None):
    """The index entries this export adds or supersedes."""
    cands = imports.candidates(col, stats, {}, PREFIX)
    return imports.to_entries(cands, existing_keys, now, stats, SOURCE, height_cm, imports.night_zones(col))
