"""A Health Connect database is read as a file SQLite can't trust (round 30, D1-15; round 33, D1-14). A crafted
export whose weight table is an FTS5 virtual table was read row by row, its shadow tables parsed in the importer: a way
into SQLite a real export never uses. Only plain tables are read now, with schema functions off and SQLite's defensive
setting on. Every database is synthetic."""

import os
import sqlite3
import tempfile
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import health_connect, imports


def db_with_virtual_weight():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "hc.db")
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE application_info_table (row_id INTEGER, package_name TEXT, app_name TEXT)")
    db.execute("CREATE VIRTUAL TABLE weight_record_table USING fts5(weight, time, zone_offset, app_info_id)")
    db.execute("CREATE TABLE steps_record_table (start_time INTEGER, start_zone_offset INTEGER, end_time INTEGER,"
               " end_zone_offset INTEGER, app_info_id INTEGER, count INTEGER)")  # fmt: skip
    db.commit()
    return db


class UntrustedTest(unittest.TestCase):
    def test_a_virtual_table_is_never_read(self):
        db = db_with_virtual_weight()
        tables = health_connect.Tables(db, imports.Stats(), db_bytes=1024**2)
        self.assertNotIn("weight_record_table", tables.readable)
        self.assertIn("steps_record_table", tables.readable)


if __name__ == "__main__":
    unittest.main()
