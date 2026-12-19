"""The QR code Copy for Liftosaur shows (round 76): byte mode at level L, ISO/IEC 18004's published values as test
vectors, every symbol read back to its bytes by the tests' own reader (qr_oracle.py), and on a machine with zbarimg, by
zbarimg too, byte for byte."""

import os
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib

import helpers  # noqa: F401  (the guard and the engine's path)
import qr_oracle
from vitruvian import qr

# ISO/IEC 18004 table 7: the bytes byte mode holds at level L, by version
CAPACITY_L = (
    17, 32, 53, 78, 106, 134, 154, 192, 230, 271, 321, 367, 425, 458, 520, 586, 644, 718, 792, 858,
    929, 1003, 1091, 1171, 1273, 1367, 1465, 1528, 1628, 1732, 1840, 1952, 2068, 2188, 2303, 2431, 2563, 2699, 2809,
    2953,
)  # fmt: skip
# ISO/IEC 18004 annex D, table D.1: the version information of versions 7, 8, 21 and 40
VERSION_INFO = {7: 0x07C94, 8: 0x085BC, 21: 0x15683, 40: 0x28C69}


def payload(n, seed):
    rng = random.Random(seed)
    return bytes(rng.choice(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789%=:/.?") for _ in range(n))


class VectorsTest(unittest.TestCase):
    def test_every_capacity_is_the_standards(self):
        self.assertEqual(tuple(qr.capacity(v) for v in range(1, 41)), CAPACITY_L)

    def test_every_data_codeword_count_is_the_standards(self):
        self.assertEqual(tuple(qr.data_codewords(v) for v in range(1, 41)), qr_oracle.DATA_L)
        self.assertEqual(tuple(qr.raw_codewords(v) for v in range(1, 41)), qr_oracle.TOTAL)

    def test_every_alignment_center_is_the_standards(self):
        self.assertEqual(qr.alignment_positions(1), [])
        for version, centers in qr_oracle.ALIGN.items():
            with self.subTest(version=version):
                self.assertEqual(tuple(qr.alignment_positions(version)), centers)

    def test_the_format_information_of_each_mask(self):
        self.assertEqual(tuple(qr.format_bits(m) for m in range(8)), qr_oracle.FORMAT_L)

    def test_the_version_information(self):
        for version, bits in VERSION_INFO.items():
            with self.subTest(version=version):
                self.assertEqual(qr.version_bits(version), bits)

    def test_reed_solomon_on_the_standards_example(self):
        """ "HELLO WORLD" at 1-M, as the standard's worked example encodes it: its 10 error-correction codewords."""
        data = [32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17]
        self.assertEqual(qr.ec_codewords(data, 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])

    def test_the_smallest_version_that_holds_it(self):
        for version, most in enumerate(CAPACITY_L, 1):
            with self.subTest(version=version):
                self.assertEqual(qr.version_for(b"a" * most), version)
                if version < 40:
                    self.assertEqual(qr.version_for(b"a" * (most + 1)), version + 1)
        self.assertIsNone(qr.version_for(b"a" * 2954))
        self.assertIsNone(qr.encode(b"a" * 2954))


class ReadBackTest(unittest.TestCase):
    def test_each_length_reads_back_whole(self):
        for n in (1, 17, 18, 32, 106, 271, 272, 858, 1500, 2303, 2499, 2953):
            with self.subTest(n=n):
                data = payload(n, n)
                grid = qr.encode(data)
                got, version, _ = qr_oracle.read(grid)
                self.assertEqual(got, data)
                self.assertEqual(version, qr.version_for(data))
                self.assertEqual(len(grid), 17 + 4 * version)

    def test_each_mask_reads_back_whole(self):
        for version_bytes in (20, 300, 1200):
            data = payload(version_bytes, 3)
            for mask in range(8):
                with self.subTest(n=version_bytes, mask=mask):
                    got, _, read_mask = qr_oracle.read(qr.encode(data, mask))
                    self.assertEqual((got, read_mask), (data, mask))

    def test_the_lowest_penalty_mask_is_chosen(self):
        data = payload(150, 9)
        scores = [qr.penalty(qr.encode(data, m)) for m in range(8)]
        self.assertEqual(qr_oracle.read(qr.encode(data))[2], scores.index(min(scores)))

    def test_each_version_has_the_standards_patterns(self):
        """The finders, separators, timing patterns, alignment patterns and dark module a reader finds a code by."""
        for version in (1, 2, 6, 7, 14, 21, 32, 40):
            grid = qr.encode(payload(CAPACITY_L[version - 1], version))
            with self.subTest(version=version):
                self.assertEqual(len(grid), 17 + 4 * version)
                self.assertEqual(qr_oracle.patterns(grid), "")

    def test_the_penalty_is_the_standards(self):
        """Each rule of the mask penalty, against the tests' own count: a mask chosen by a wrong score still reads,
        so only this catches it."""
        for data in (payload(30, 3), payload(150, 9), payload(600, 4)):
            for mask in range(8):
                grid = qr.encode(data, mask)
                with self.subTest(n=len(data), mask=mask):
                    self.assertEqual(qr.penalty(grid), qr_oracle.penalty(grid))

    def test_a_changed_module_is_refused_by_the_reader(self):
        grid = qr.encode(payload(100, 1))
        grid[len(grid) - 1][len(grid) - 1] = not grid[len(grid) - 1][len(grid) - 1]
        with self.assertRaises(qr_oracle.Unreadable):
            qr_oracle.read(grid)

    def test_the_runs_paint_every_dark_module_inside_the_quiet_zone(self):
        grid = qr.encode(payload(200, 2))
        painted = {(x, y) for x0, y, w in qr.runs(grid) for x in range(x0, x0 + w)}
        dark = {(c + qr.QUIET, r + qr.QUIET) for r, row in enumerate(grid) for c, on in enumerate(row) if on}
        self.assertEqual(painted, dark)


def png(grid, path, scale=3):
    """The symbol as a grayscale PNG with its quiet zone, written by the standard library."""
    side = (len(grid) + 2 * qr.QUIET) * scale
    rows = []
    for y in range(len(grid) + 2 * qr.QUIET):
        r = y - qr.QUIET
        line = bytearray()
        for x in range(len(grid) + 2 * qr.QUIET):
            c = x - qr.QUIET
            on = 0 <= r < len(grid) and 0 <= c < len(grid) and grid[r][c]
            line += bytes([0 if on else 255]) * scale
        rows += [b"\0" + bytes(line)] * scale

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", side, side, 8, 0, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(rows))))
        f.write(chunk(b"IEND", b""))


@unittest.skipUnless(shutil.which("zbarimg"), "zbarimg isn't installed here")
class ZbarTest(unittest.TestCase):
    def test_zbarimg_reads_each_code_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as folder:
            for n in (17, 300, 1100, 2303, 2499, 2953):
                for mask in (None, 2, 6):
                    with self.subTest(n=n, mask=mask):
                        data = payload(n, n + 1)
                        path = os.path.join(folder, f"{n}-{mask}.png")
                        png(qr.encode(data, mask), path)
                        out = subprocess.run(
                            ["zbarimg", "--quiet", "--raw", "-Sbinary", path], capture_output=True, timeout=60
                        )
                        self.assertEqual(out.returncode, 0, out.stderr)
                        self.assertEqual(out.stdout.removesuffix(b"\n"), data)


if __name__ == "__main__":
    unittest.main()
