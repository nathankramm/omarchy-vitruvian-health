"""Round 38, M14 (R27-D7) and D2-3, D2-7: a crafted Health Connect.zip of 10 KB took a gigabyte of memory. Its
database reused one leaf page under every pointer of its tree, so one scan read hundreds of thousands of rows from a
file a few dozen KB long; and every app and sleep stage was kept while it was read. A database whose tables list more
rows than its bytes can hold is now refused before a row is read, what is kept is bounded, and a virtual table is
known by SQLite's own kind, never by its schema's text. Every database is synthetic."""

import os
import sqlite3
import struct
import tempfile
import time
import unittest
import zipfile
from unittest import mock

import helpers
import scenarios
from test_health_connect import run_import
from vitruvian import health_connect, imports

PAGE = 4096
INTERIOR, LEAF = 5, 13
STAGES = "CREATE TABLE sleep_stages_table (parent_key INT, stage_start_time INT, stage_end_time INT, stage_type INT)"
SESSIONS = (
    "CREATE TABLE sleep_session_record_table (row_id INTEGER PRIMARY KEY, start_time INT, start_zone_offset INT,"
    " end_time INT, end_zone_offset INT, app_info_id INT)"
)
APPS = "CREATE TABLE application_info_table (row_id INTEGER PRIMARY KEY, package_name TEXT, app_name TEXT)"


def _folder():
    return tempfile.mkdtemp(prefix="hc-", dir=os.environ["VITRUVIAN_HOME"])


def _zip(db_path):
    out = os.path.join(os.path.dirname(db_path), "Health Connect.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(db_path, health_connect.MEMBER)
    return out


class _Pages:
    """A database file's pages, to point every child of an interior page at one leaf."""

    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            self.data = bytearray(f.read())

    def at(self, n):
        return (n - 1) * PAGE

    def kind(self, n):
        return self.data[self.at(n)]

    def children(self, n):
        at = self.at(n)
        cells = struct.unpack_from(">H", self.data, at + 3)[0]
        ptrs = [struct.unpack_from(">H", self.data, at + 12 + 2 * i)[0] for i in range(cells)]
        return [struct.unpack_from(">I", self.data, at + p)[0] for p in ptrs] + [
            struct.unpack_from(">I", self.data, at + 8)[0]
        ]

    def interior(self, n, cells, child):
        body = bytearray(PAGE)
        end = PAGE
        ptrs = []
        for key in range(1, cells + 1):
            cell = struct.pack(">I", child) + bytes([0x80 | (key >> 7), key & 0x7F])
            end -= len(cell)
            body[end : end + len(cell)] = cell
            ptrs.append(end)
        body[0] = INTERIOR
        struct.pack_into(">HHHBI", body, 1, 0, cells, end, 0, child)
        for i, p in enumerate(ptrs):
            struct.pack_into(">H", body, 12 + 2 * i, p)
        self.data[self.at(n) : self.at(n) + PAGE] = body

    def save(self):
        with open(self.path, "wb") as f:
            f.write(self.data)


def reused_pages_db(rows=4000, pointers=200):
    """sleep_stages_table's root names one leaf `pointers` + 1 times: a scan reads that many leaves' rows."""
    path = os.path.join(_folder(), health_connect.MEMBER)
    db = sqlite3.connect(path)
    db.execute(f"PRAGMA page_size = {PAGE}")
    db.executescript(
        f"{APPS}; INSERT INTO application_info_table VALUES (1, 'com.example', 'App'); {SESSIONS}; {STAGES};"
    )
    db.execute(
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < ?)"
        " INSERT INTO sleep_stages_table SELECT 1, 0, 1, 2 FROM c",
        (rows,),
    )
    db.commit()
    (root,) = db.execute("SELECT rootpage FROM sqlite_master WHERE name = 'sleep_stages_table'").fetchone()
    db.close()
    pages = _Pages(path)
    assert pages.kind(root) == INTERIOR
    leaf = pages.children(root)[0]
    assert pages.kind(leaf) == LEAF
    pages.interior(root, pointers, leaf)
    pages.save()
    return path


def plain_db(apps=0, stages=0):
    path = os.path.join(_folder(), health_connect.MEMBER)
    db = sqlite3.connect(path)
    db.executescript(f"{APPS}; {SESSIONS}; {STAGES};")
    db.execute("INSERT INTO sleep_session_record_table VALUES (1, 0, 0, 3600000, 0, 1)")
    db.executemany(
        "INSERT INTO application_info_table VALUES (?, ?, ?)", [(n, f"com.app{n}", f"App {n}") for n in range(apps)]
    )
    db.executemany(
        "INSERT INTO sleep_stages_table VALUES (1, ?, ?, 2)", [(n * 60000, n * 60000 + 1) for n in range(stages)]
    )
    db.commit()
    return db, path


def double_spaced_virtual_db():
    """weight_record_table an FTS5 table whose schema text reads "CREATE VIRTUAL  TABLE" (round 38, D2-7)."""
    db, path = plain_db()
    db.execute("CREATE VIRTUAL TABLE weight_record_table USING fts5(time, zone_offset, app_info_id, weight)")
    db.execute("INSERT INTO weight_record_table VALUES (1, 'x', 1, 80000)")
    db.commit()
    db.execute("PRAGMA writable_schema = ON")
    db.execute(
        "UPDATE sqlite_master SET sql = replace(sql, 'CREATE VIRTUAL TABLE', 'CREATE VIRTUAL  TABLE')"
        " WHERE name = 'weight_record_table'"
    )
    db.commit()
    db.close()
    return path


class ReusedPagesTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_more_rows_than_the_file_holds_is_refused_before_reading(self):
        path = reused_pages_db()
        with sqlite3.connect(path) as db:
            (listed,) = db.execute("SELECT COUNT(*) FROM sleep_stages_table").fetchone()
        # the crafted tree lists far more rows than its bytes could hold
        self.assertGreater(listed, os.path.getsize(path) // health_connect.MIN_ROW_BYTES)
        started = time.monotonic()
        out, code = run_import(self.home, _zip(path))
        self.assertNotEqual(code, 0, out)
        self.assertIn(health_connect.ROWS_PAST, out["error"])
        self.assertLess(time.monotonic() - started, 30)
        unpacked = os.path.join(self.home, "unpacked")
        self.assertEqual(os.listdir(unpacked) if os.path.isdir(unpacked) else [], [])

    def test_the_count_stops_at_the_bound(self):
        db = sqlite3.connect(reused_pages_db())
        self.addCleanup(db.close)
        with self.assertRaises(health_connect.NotAnExport):
            health_connect.Tables(db, imports.Stats(), db_bytes=8 * 100)
        # a real one, as many rows as its bytes can hold, reads: 10 stages and 1 session
        db2, path2 = plain_db(stages=10)
        self.addCleanup(db2.close)
        tables = health_connect.Tables(db2, imports.Stats(), db_bytes=os.path.getsize(path2))
        self.assertIn("sleep_stages_table", tables.readable)
        health_connect.Tables(db2, imports.Stats(), db_bytes=8 * 11)
        with self.assertRaises(health_connect.NotAnExport):
            health_connect.Tables(db2, imports.Stats(), db_bytes=8 * 11 - 1)


class KeptTest(unittest.TestCase):
    def test_apps_past_the_bound_are_counted_not_kept(self):
        db, path = plain_db(apps=12)
        self.addCleanup(db.close)
        col, stats = imports.Collector(), imports.Stats()
        with mock.patch.object(health_connect, "MAX_APPS", 5):
            apps = health_connect._apps(health_connect.Tables(db, stats, os.path.getsize(path)), col)
        self.assertEqual(len(apps), 5)
        self.assertEqual(col.too_many, 7)

    def test_stages_past_the_bound_are_counted_not_kept(self):
        db, path = plain_db(stages=30)
        self.addCleanup(db.close)
        col, stats = imports.Collector(), imports.Stats()
        with mock.patch.object(imports, "MAX_SLEEP_RECORDS", 20):
            health_connect._sleep(health_connect.Tables(db, stats, os.path.getsize(path)), col, stats, {})
        self.assertEqual(col.too_many, 10)


class VirtualTableTest(unittest.TestCase):
    def test_a_second_space_still_names_a_virtual_table(self):
        path = double_spaced_virtual_db()
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        tables = health_connect.Tables(db, imports.Stats(), os.path.getsize(path))
        self.assertNotIn("weight_record_table", tables.readable)
        self.assertIn("sleep_stages_table", tables.readable)


if __name__ == "__main__":
    unittest.main()
