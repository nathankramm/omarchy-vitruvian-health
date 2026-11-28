"""A damaged export says it is damaged (round 30, D1-8; D2-7). An Apple export cut short read "This file is not an
Apple Health export", and one damaged part way "something Vitruvian didn't expect (error)". The first now says the zip
ends before its last file, the second that it isn't a whole zip file, each with the way on: export it again. A file
that is no zip at all is still not an export. Every export is synthetic."""

import os
import unittest

import helpers
import scenarios
from test_apple_health import HK, make_zip, rec


def an_export():
    rows = [
        rec(HK + "BodyMass", str(90 + i % 9), f"2026-10-{1 + i % 27:02d} 07:00:00 -0500", unit="kg") for i in range(400)
    ]
    return make_zip(rows)


def imported(path):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    return helpers.run(home, "import-apple-health", path, check=False)[0]["error"]


class DamagedTest(unittest.TestCase):
    def test_cut_short(self):
        path = an_export()
        with open(path, "rb") as f:
            data = f.read()
        with open(path, "wb") as f:
            f.write(data[: len(data) * 2 // 3])
        self.assertIn("This zip is damaged: it ends before its last file.", imported(path))

    def test_damaged_part_way(self):
        path = an_export()
        with open(path, "rb") as f:
            data = bytearray(f.read())
        for i in range(len(data) // 3, len(data) // 3 + 40):
            data[i] ^= 0x5A
        with open(path, "wb") as f:
            f.write(bytes(data))
        self.assertIn("it isn't a whole zip file", imported(path))

    def test_no_zip_at_all(self):
        path = an_export()
        with open(path, "wb") as f:
            f.write(b"%PDF-1.4 not a zip")
        self.assertEqual(imported(path), "This file is not an Apple Health export (export.zip).")
        self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
