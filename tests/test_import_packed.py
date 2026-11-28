"""Round 38, D1-9, D2-3 and D2-8: what a file unpacks to, against what it holds. 1,900 zip entries naming one 500 KB
file passed the bomb check one entry at a time and wrote 950 MB; a Health Connect database of a header and zeros wrote
1.5 GB from a 1.5 MB zip before it was refused; and 3 GB of spaces in an 8.5 MB Apple export read for as long as its
author chose. Each is refused now, and a real export still reads. Every file is synthetic."""

import binascii
import os
import sqlite3
import struct
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_apple_health import EXPORT_DAY, HK, entries, rec
from test_health_connect import run_import as run_hc_import
from vitruvian import apple_health, health_connect, unzip, whoop

READERS = (apple_health, health_connect, whoop)


def _folder():
    return tempfile.mkdtemp(prefix="packed-", dir=os.environ["VITRUVIAN_HOME"])


def overlapping_zip(entries=40, size=64 * 1024):
    """`entries` central-directory entries all naming one stored file, as a zip bomb's do."""
    body = os.urandom(size)
    crc = binascii.crc32(body)
    name = b"a.txt"
    local = struct.pack("<4sHHHHHIIIHH", b"PK\x03\x04", 20, 0, 0, 0, 0x21, crc, size, size, len(name), 0) + name + body
    central = b"".join(
        struct.pack(
            "<4sHHHHHHIIIHHHHHII", b"PK\x01\x02", 20, 20, 0, 0, 0, 0x21, crc, size, size, len(name), 0, 0, 0, 0, 0, 0
        )  # fmt: skip
        + name
        for _ in range(entries)
    )
    end = struct.pack("<4sHHHHIIH", b"PK\x05\x06", 0, 0, entries, entries, len(central), len(local), 0)
    path = os.path.join(_folder(), "labs.zip")
    with open(path, "wb") as f:
        f.write(local + central + end)
    return path


def zeroed_health_connect_zip(megabytes=20):
    """A Health Connect database: one table, then megabytes of zeros, packed at deflate's best."""
    folder = _folder()
    db_path = os.path.join(folder, health_connect.MEMBER)
    db = sqlite3.connect(db_path)
    db.execute("CREATE TABLE application_info_table (row_id INTEGER PRIMARY KEY, package_name TEXT, app_name TEXT)")
    db.commit()
    db.close()
    with open(db_path, "ab") as f:
        f.write(bytes(megabytes * 1024 * 1024))
    path = os.path.join(folder, "Health Connect.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(db_path, health_connect.MEMBER)
    return path


def apple_zip(middle, tail_records=1):
    """An Apple Health export: `middle` (bytes, written as is) between the header and a weigh-in."""
    path = os.path.join(_folder(), "export.zip")
    head = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>\n'
        f'<HealthData locale="en_US">\n <ExportDate value="{EXPORT_DAY}"/>\n'
    )
    weigh_in = " " + rec(HK + "BodyMass", "200", "2026-10-20 07:00:00 -0500", unit="lb", source="Scale") + "\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        with z.open("apple_health_export/export.xml", "w") as out:
            out.write(head.encode())
            for piece in middle:
                out.write(piece)
            out.write((weigh_in * tail_records + "</HealthData>\n").encode())
    return path


class OverlapTest(unittest.TestCase):
    def test_entries_sharing_one_file_are_refused(self):
        path = overlapping_zip()
        parent = os.path.join(_folder(), "unpacked")
        with self.assertRaises(unzip.Refused) as caught:
            unzip.unpack(path, READERS, parent)
        self.assertIn("unpacks to far more than it holds", str(caught.exception))
        self.assertEqual(os.listdir(parent) if os.path.isdir(parent) else [], [])

    def test_a_real_zip_of_several_files_opens(self):
        path = os.path.join(_folder(), "labs.zip")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n in range(5):
                z.writestr(f"page {n}.txt", os.urandom(2000).hex())
        found = unzip.unpack(path, READERS, os.path.join(_folder(), "unpacked"))
        self.assertEqual(len(found.documents), 5)


class HealthConnectPackedTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_database_of_zeros_is_refused_as_any_bomb_is(self):
        path = zeroed_health_connect_zip()
        with zipfile.ZipFile(path) as z:
            info = z.getinfo(health_connect.MEMBER)
        self.assertGreater(info.file_size, unzip.MAX_RATIO * info.compress_size)
        out, code = run_hc_import(self.home, path)
        self.assertNotEqual(code, 0, out)
        self.assertIn(health_connect.PACKED_PAST, out["error"])


class PaddedExportTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def _refused(self, path):
        out, code = helpers.run(self.home, "import-apple-health", path, check=False)
        self.assertNotEqual(code, 0, out)
        self.assertIn("damaged", out["error"])
        self.assertEqual(entries(self.home, "weight"), [])

    def test_spaces_between_records_are_refused(self):
        self._refused(apple_zip([b" " * (1024 * 1024)] * 20))

    def test_spaces_inside_tags_are_refused(self):
        tag = b' <ActivitySummary dateComponents="2026-10-01"' + b" " * (1024 * 1024) + b"/>\n"
        self._refused(apple_zip([tag] * 20))

    def test_a_long_real_export_reads(self):
        summary = b' <ActivitySummary dateComponents="2026-10-01" activeEnergyBurned="0" appleExerciseTime="0"/>\n'
        out, code = helpers.run(self.home, "import-apple-health", apple_zip([summary * 100_000] * 3), check=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(entries(self.home, "weight")), 1)


if __name__ == "__main__":
    unittest.main()
