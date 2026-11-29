"""Round 49b (D448): the engine reads alike on every Python from 3.12 up. CPython 3.12.3, Ubuntu 24.04's, refuses at
open a zip that names one file twice at one place ("Overlapped entries"), where a later Python only warns, and an
encrypted file is refused on every Python: a file zipfile refuses is never the export, and the next name is still read.
CPython 3.12's readline on a zip's file reads past its limit (1,048,972 bytes for 1,048,576), 3.14's stops at it: a tag
longer than two megabytes is a damaged file whatever pieces the Python reads. As root, as a container may run the
suite, each test of a file the engine can't open skips, saying why (D449). Every export is synthetic."""

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock
from xml.parsers import expat

import helpers
import scenarios
from test_apple_health import EXPORT_DAY, HK, entries, rec, run_import
from vitruvian import apple_health, unzip

WEIGH_IN = rec(HK + "BodyMass", "200", "2026-10-20 07:00:00 -0500", unit="lb", source="Scale")
MB = 1024 * 1024
# how far past its limit CPython 3.12's readline read a zip's file here (3.12.3 and 3.12.16 alike); 3.14's reads none
OVER_ON_3_12 = 396


def export_xml(lines):
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<HealthData locale="es_ES">',
            f' <ExportDate value="{EXPORT_DAY}"/>',
            *[" " + line for line in lines],
            "</HealthData>",
        ]
    )


def with_first_encrypted(entries_):
    """A zip of (name, text) whose first file carries the "encrypted" bit, in its own header and in the directory."""
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "exportar.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in entries_:
            z.writestr(name, text)
    with open(path, "rb") as f:
        b = bytearray(f.read())
    for sig, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = b.find(sig) + at
        struct.pack_into("<H", b, i, struct.unpack_from("<H", b, i)[0] | 0x1)
    with open(path, "wb") as f:
        f.write(b)
    return path


def member(z):
    """export_member's answer, or a failure naming what escaped it (a crash is no verdict)."""
    try:
        return apple_health.export_member(z)
    except unzip.ZIP_ERRORS as e:
        raise AssertionError(f"zipfile's refusal escaped export_member: {e!r}") from None


class RefusedMemberTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_an_encrypted_file_read_first_hides_no_export(self):
        """a.xml is read first (the zip's root before a folder) and refused on every Python: the export after it is
        still found, and imported."""
        path = with_first_encrypted([("a.xml", "<x/>"), ("Exportar/exportar.xml", export_xml([WEIGH_IN]))])
        with zipfile.ZipFile(path) as z:
            self.assertEqual(member(z), "Exportar/exportar.xml")
        self.assertTrue(apple_health.is_export(path))
        out, code = run_import(self.home, path)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(entries(self.home, "weight")), 1, out)

    def test_overlapped_entries_refused_at_open_as_on_3_12_3(self):
        """zipfile's own refusal at open, on whatever Python runs this: the one name read is no export."""
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "many.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("a.xml", "<x/>")
            z.writestr("b/c.xml", "<x/>")
        with zipfile.ZipFile(path) as z:
            opened = []

            def refused(name, *_a, **_k):
                opened.append(name)
                raise zipfile.BadZipFile(f"Overlapped entries: {name!r} (possible zip bomb)")

            z.open = refused
            self.assertIsNone(member(z))
        self.assertEqual(opened, ["a.xml", "b/c.xml"])


def export_zip(lines):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "export.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("apple_health_export/export.xml", export_xml(lines))
    return path


def readline_past_limit(over):
    """ZipExtFile.readline as a Python reads it: up to `over` bytes past its limit, never past a line's end."""

    def readline(self, limit=-1):
        out = bytearray()
        while limit < 0 or len(out) < limit + over:
            ahead = self.peek(1)
            if not ahead:
                break
            room = len(ahead) if limit < 0 else min(len(ahead), limit + over - len(out))
            piece = ahead[:room]
            if b"\n" in piece:
                piece = piece[: piece.index(b"\n") + 1]
            out += self.read(len(piece))
            if out.endswith(b"\n"):
                break
        return bytes(out)

    return readline


class LongTagTest(unittest.TestCase):
    def verdict(self, lines, over):
        path = export_zip(lines)
        with mock.patch.object(zipfile.ZipExtFile, "readline", readline_past_limit(over)):
            try:
                col, _ = apple_health.parse(path)
            except expat.ExpatError:
                return "damaged"
        return f"{len(col.every)} read"

    def test_a_tag_over_two_megabytes_whatever_the_pieces(self):
        for over in (0, OVER_ON_3_12):
            for size in (MB * 22 // 10, 3 * MB, 5 * MB):
                with self.subTest(over=over, size=size):
                    huge = WEIGH_IN.replace('sourceName="Scale"', 'sourceName="' + "S" * size + '"')
                    self.assertEqual(self.verdict([huge], over), "damaged")

    def test_a_tag_under_a_megabyte_is_read_whatever_the_pieces(self):
        long = WEIGH_IN.replace('sourceName="Scale"', 'sourceName="' + "S" * (MB * 9 // 10) + '"')
        for over in (0, OVER_ON_3_12):
            with self.subTest(over=over):
                self.assertEqual(self.verdict([long], over), "1 read")

    def test_text_between_tags_is_no_tag(self):
        """Three megabytes of spaces between two tags are text, never a tag that runs on: the record after is read."""
        for over in (0, OVER_ON_3_12):
            with self.subTest(over=over):
                self.assertEqual(self.verdict([" " * (3 * MB), WEIGH_IN], over), "1 read")


def unshare_root():
    """`unshare -r`: this user as root in a namespace of its own, which reads past modes on the user's files as root
    does; None where the kernel or the tool refuses it, or the suite is root already."""
    if helpers.AS_ROOT or not shutil.which("unshare"):
        return None
    probe = subprocess.run(["unshare", "-r", "true"], capture_output=True)
    return ["unshare", "-r"] if probe.returncode == 0 else None


# every module with a test of a file or folder the engine can't open, or a browser that won't start as root
NO_BROWSER = "needs Chromium or Chrome that can start here"
AS_ROOT_SKIPS = {
    "test_folder_is_file": 2,
    "test_plain_errors.EngineFailureTest": 2,
    "test_engine_rules.ThemeVerbTest": 1,
    "test_print_offline": 1,
}


class RootTest(unittest.TestCase):
    def test_each_skips_as_root_saying_why(self):
        root = unshare_root()
        if root is None:
            self.skipTest("unshare -r is not available here")
        env = dict(os.environ, VITRUVIAN_HOME=tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]))
        for name, skips in AS_ROOT_SKIPS.items():
            with self.subTest(name=name):
                run = subprocess.run(
                    [*root, sys.executable, "-B", "-m", "unittest", "-v", name],
                    cwd=os.path.join(helpers.REPO, "tests"),
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=300,
                )
                self.assertEqual(run.returncode, 0, run.stderr[-3000:])
                said = sum(run.stderr.count(f"skipped {why!r}") for why in (helpers.PAST_MODES, NO_BROWSER))
                self.assertEqual(said, skips, run.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
