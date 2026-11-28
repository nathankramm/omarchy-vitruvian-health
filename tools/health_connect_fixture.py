#!/usr/bin/env python3
"""Writes a synthetic Android Health Connect export, "Health Connect.zip" (D140).

    python3 -B tools/health_connect_fixture.py OUT.zip [--today YYYY-MM-DD]

Every value is invented. The layout is a real export's: Health Connect.zip as Health Connect made
it on Android 17 (schema 26, D197), one zip entry, health_connect_export.db, a copy of
healthconnect.db with the logs emptied (AOSP packages/modules/HealthFitness, ExportManager.java,
Compressor.java). Every table below is created as that database creates it; the real one has 78
tables, the rest never read. Times carry milliseconds, as a phone's do. The tests build their own
exports with Export; the command line writes a small 30-day one dated relative to --today, for a
live drop.
"""

import datetime as dt
import os
import sqlite3
import sys
import tempfile
import zipfile

MEMBER = "health_connect_export.db"
# the columns every record table starts with, then its own, then the generated local times and the keys
RECORD = (
    "row_id INTEGER PRIMARY KEY AUTOINCREMENT, uuid BLOB NOT NULL UNIQUE, last_modified_time INTEGER, "
    "client_record_id TEXT, client_record_version TEXT, device_info_id INTEGER, app_info_id INTEGER, "
    "recording_method INTEGER, dedupe_hash BLOB UNIQUE, device_data_provider_id INTEGER"
)
INSTANT = "time INTEGER, zone_offset INTEGER, local_date INTEGER"
INTERVAL = (
    "start_time INTEGER, start_zone_offset INTEGER, end_time INTEGER, end_zone_offset INTEGER, local_date INTEGER"
)
LOCAL_TIME = "local_date_time INTEGER AS (time + 1000 * zone_offset)"
LOCAL_TIMES = (
    "local_date_time_start_time INTEGER AS (start_time + 1000 * start_zone_offset), "
    "local_date_time_end_time INTEGER AS (end_time + 1000 * end_zone_offset)"
)
KEYS = (
    "FOREIGN KEY (device_info_id) REFERENCES device_info_table(row_id) ON DELETE CASCADE, "
    "FOREIGN KEY (app_info_id) REFERENCES application_info_table(row_id) ON DELETE CASCADE, "
    "FOREIGN KEY (device_data_provider_id) REFERENCES device_data_provider_metadata_table(row_id) ON DELETE CASCADE"
)


def instant_table(columns):
    return f"{RECORD}, {INSTANT}, {columns}, {LOCAL_TIME}, {KEYS}"


def interval_table(columns):
    return f"{RECORD}, {INTERVAL}, {columns}, {LOCAL_TIMES}, {KEYS}"


TABLES = {
    "application_info_table": (
        "row_id INTEGER PRIMARY KEY, package_name TEXT NOT NULL UNIQUE, app_name TEXT, app_icon BLOB, "
        "record_types_used TEXT, device_info_id INTEGER REFERENCES device_info_table(row_id) ON DELETE SET NULL"
    ),
    "device_info_table": (
        "row_id INTEGER PRIMARY KEY, manufacturer TEXT, model TEXT, device_type INTEGER, device_id TEXT, "
        "display_name TEXT"
    ),
    "access_logs_table": (
        "row_id INTEGER PRIMARY KEY AUTOINCREMENT, app_id INTEGER NOT NULL, record_type TEXT NOT NULL, "
        "access_time INTEGER NOT NULL, operation_type INTEGER NOT NULL, medical_resource_type TEXT, "
        "medical_data_source_accessed INTEGER"
    ),
    "change_logs_table": (
        "row_id INTEGER PRIMARY KEY AUTOINCREMENT, record_type INTEGER, app_id INTEGER, uuids BLOB NOT NULL, "
        "operation_type INTEGER, time INTEGER, medical_resource_type INTEGER, medical_data_source_id INTEGER"
    ),
    "weight_record_table": instant_table("weight REAL"),
    "blood_pressure_record_table": instant_table(
        "measurement_location TEXT NOT NULL, systolic REAL, diastolic REAL, body_position TEXT NOT NULL"
    ),
    "resting_heart_rate_record_table": instant_table("beats_per_minute INTEGER"),
    "vo2_max_record_table": instant_table("measurement_method INTEGER, vo2_milliliters_per_minute_kilogram REAL"),
    "height_record_table": instant_table("height REAL"),
    "heart_rate_variability_rmssd_record_table": instant_table("heart_rate_variability_millis REAL NOT NULL"),
    "body_fat_record_table": instant_table("percentage REAL"),
    "lean_body_mass_record_table": instant_table("mass REAL"),
    "steps_record_table": interval_table("count INTEGER"),
    "sleep_session_record_table": interval_table("notes TEXT, title TEXT"),
    "sleep_stages_table": (
        "parent_key INTEGER NOT NULL, stage_start_time INTEGER NOT NULL, stage_end_time INTEGER NOT NULL, "
        "stage_type INTEGER NOT NULL, "
        "FOREIGN KEY (parent_key) REFERENCES sleep_session_record_table(row_id) ON DELETE CASCADE"
    ),
}
# the database's schema version (PRAGMA user_version) on Android 17
SCHEMA_VERSION = 26
# the one value column of each one-moment table
VALUE = {
    "weight_record_table": "weight",
    "resting_heart_rate_record_table": "beats_per_minute",
    "vo2_max_record_table": "vo2_milliliters_per_minute_kilogram",
    "height_record_table": "height",
    "heart_rate_variability_rmssd_record_table": "heart_rate_variability_millis",
    "body_fat_record_table": "percentage",
    "lean_body_mass_record_table": "mass",
}
CDT = dt.timezone(dt.timedelta(hours=-5))


def ms(when):
    return round(when.timestamp() * 1000)


def offset(when):
    return int(when.utcoffset().total_seconds())


def local_date(when):
    return (when.date() - dt.date(1970, 1, 1)).days


class Export:
    """Rows to write; every `when` is an aware datetime in the phone's own offset."""

    def __init__(self):
        self.apps = []  # (row_id, package, name)
        self.rows = []  # (table, {column: value})
        self.stages = []  # (session index into rows, start, end, type)

    def app(self, package, name):
        row_id = len(self.apps) + 1
        self.apps.append((row_id, package, name))
        return row_id

    def _record(self, table, app, **cols):
        self.rows.append((table, {"app_info_id": app, **cols}))
        return len(self.rows) - 1

    def instant(self, table, when, value, app):
        return self._record(
            table, app, time=ms(when), zone_offset=offset(when), local_date=local_date(when), **{VALUE[table]: value}
        )

    def weight(self, when, grams, app):
        return self.instant("weight_record_table", when, grams, app)

    def blood_pressure(self, when, systolic, diastolic, app):
        cols = {"measurement_location": "0", "systolic": systolic, "diastolic": diastolic, "body_position": "0"}
        return self._record(
            "blood_pressure_record_table",
            app,
            time=ms(when),
            zone_offset=offset(when),
            local_date=local_date(when),
            **cols,
        )

    def _interval(self, table, start, end, app, **cols):
        return self._record(
            table,
            app,
            start_time=ms(start),
            start_zone_offset=offset(start),
            end_time=ms(end),
            end_zone_offset=offset(end),
            local_date=local_date(start),
            **cols,
        )

    def steps(self, start, end, count, app):
        return self._interval("steps_record_table", start, end, app, count=count)

    def sleep(self, start, end, app, stages=()):
        """stages: [(start, end, type)]; types 1 awake, 2 sleeping, 3 out of bed, 4 light, 5 deep,
        6 REM, 7 awake in bed (SleepSessionRecord.java)."""
        index = self._interval("sleep_session_record_table", start, end, app)
        self.stages += [(index, s, e, kind) for s, e, kind in stages]
        return index

    def write(self, path, made, sql=()):
        """The zip, its entry stamped `made` (local time, as Java's ZipOutputStream stamps it);
        `sql` runs on the finished database (a test's damage: a dropped column, a NULL offset)."""
        folder = tempfile.mkdtemp(prefix="hc-fixture-")
        db_path = os.path.join(folder, MEMBER)
        try:
            self._write_db(db_path, sql)
            info = zipfile.ZipInfo(MEMBER, date_time=made.timetuple()[:6])
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(db_path, "rb") as f, zipfile.ZipFile(path, "w") as z:
                z.writestr(info, f.read())
        finally:
            for name in os.listdir(folder):
                os.remove(os.path.join(folder, name))
            os.rmdir(folder)
        return path

    def _write_db(self, db_path, sql):
        db = sqlite3.connect(db_path)
        try:
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            for table, columns in TABLES.items():
                db.execute(f"CREATE TABLE {table} ({columns})")
            db.executemany(
                "INSERT INTO application_info_table (row_id, package_name, app_name) VALUES (?, ?, ?)", self.apps
            )
            row_ids = [self._insert(db, n, table, cols) for n, (table, cols) in enumerate(self.rows, 1)]
            for index, start, end, kind in self.stages:
                db.execute(
                    "INSERT INTO sleep_stages_table (parent_key, stage_start_time, stage_end_time, stage_type) "
                    "VALUES (?, ?, ?, ?)",
                    (row_ids[index], ms(start), ms(end), kind),
                )
            for statement in sql:
                db.execute(statement)
            db.commit()
        finally:
            db.close()

    @staticmethod
    def _insert(db, n, table, cols):
        cols = {"uuid": n.to_bytes(16, "big"), "last_modified_time": 0, "recording_method": 0, **cols}
        names = ", ".join(cols)
        marks = ", ".join("?" for _ in cols)
        return db.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", tuple(cols.values())).lastrowid


def sample(today):
    """30 days from a phone, a watch app and a cuff, made the morning of `today`."""
    e = Export()
    fit = e.app("com.google.android.apps.fitness", "Sample Fit")
    watch = e.app("com.example.samplewatch", "Sample Watch")
    cuff = e.app("com.example.samplecuff", "Sample Cuff")
    e.instant("height_record_table", at(today, 400, 8), 1.88, fit)
    for ago in range(1, 31):
        day = today - dt.timedelta(days=ago)
        e.weight(at(day, 0, 7), 96800 - ago * 60.0, fit)
        e.instant("resting_heart_rate_record_table", at(day, 0, 6), 56 + ago % 4, watch)
        e.instant("heart_rate_variability_rmssd_record_table", at(day, 0, 5), 52.0 + ago % 6, watch)
        e.steps(at(day, 0, 9), at(day, 0, 12), 3200 + (ago % 5) * 400, fit)
        e.steps(at(day, 0, 9), at(day, 0, 18), 7400 + (ago % 6) * 500, watch)
        start = at(day, 1, 22, 45)
        e.sleep(
            start,
            at(day, 0, 6, 30),
            watch,
            [
                (start, at(day, 0, 1), 4),
                (at(day, 0, 1), at(day, 0, 2), 5),
                (at(day, 0, 2), at(day, 0, 2, 10), 1),
                (at(day, 0, 2, 10), at(day, 0, 4), 6),
                (at(day, 0, 4), at(day, 0, 6, 30), 4),
            ],
        )
        if ago % 3 == 0:
            e.blood_pressure(at(day, 0, 7, 30), 124.0 + ago % 5, 79.0 + ago % 3, cuff)
    e.instant("vo2_max_record_table", at(today, 12, 8), 45.2, watch)
    e.instant("body_fat_record_table", at(today, 2, 7), 19.4, fit)
    e.instant("lean_body_mass_record_table", at(today, 2, 7), 77800.0, fit)
    return e


def at(day, days_before, hour, minute=0):
    """A sample time, its seconds and milliseconds as a phone stamps them."""
    d = day - dt.timedelta(days=days_before)
    return dt.datetime(d.year, d.month, d.day, hour, minute, 35, 153000, tzinfo=CDT)


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2].strip())
        return 2
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    sample(today).write(argv[0], at(today, 0, 8))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
