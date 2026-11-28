"""Round 35, D1-6 (R30-D1-8): six odd zips answered "Vitruvian's engine hit a problem it didn't expect. Restarting
won't fix it.", and two left the documents unpacked before the fault in the data folder: names flagged UTF-8 that
aren't, a "version needed" above what Python reads, a lone Health Connect database that is encrypted or has a damaged
stream, an encrypted WHOOP file, an entry named ".", and a zip inside whose names aren't the UTF-8 they claim. Each is
now refused in plain words with nothing left, or, inside another zip, named and left out while the rest goes on.
Every zip is synthetic."""

import io
import os
import struct
import tempfile
import unittest
import zipfile

import helpers
import scenarios

DOC = ("labs/2026 lipid panel.txt", "LDL 104 mg/dL 10/14/2026")
WHOOP_HEAD = "Cycle start time,Cycle timezone,Wake onset,Resting heart rate (bpm),Heart rate variability (ms)\n"


def zbytes(entries, comp=zipfile.ZIP_DEFLATED):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", comp) as f:
        for n, data in entries:
            f.writestr(n, data)
    return b.getvalue()


def flagged(raw, bit, local_at=6, central_at=8):
    """Each header's flag word with `bit` set: 0x800 says the names are UTF-8, 0x1 that the file is encrypted."""
    b = bytearray(raw)
    for sig, off in ((b"PK\x03\x04", local_at), (b"PK\x01\x02", central_at)):
        i = 0
        while (i := b.find(sig, i)) >= 0:
            struct.pack_into("<H", b, i + off, struct.unpack_from("<H", b, i + off)[0] | bit)
            i += 4
    return bytes(b)


def bad_names(raw):
    return flagged(raw.replace(b"report.txt", b"rep\xff\xfet.txt"), 0x800)


def version_99(raw):
    b = bytearray(raw)
    struct.pack_into("<H", b, b.find(b"PK\x01\x02") + 6, 99)
    return bytes(b)


def damaged_stream(raw, name):
    b = bytearray(raw)
    at = b.find(b"PK\x03\x04") + 30 + len(name)
    for k in range(at, at + 40):
        b[k] ^= 0xFF
    return bytes(b)


def written(name, raw):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    with open(path, "wb") as f:
        f.write(raw)
    return path


def left(home):
    folder = os.path.join(home, "unpacked")
    return [os.path.join(r, f) for r, _, fs in os.walk(folder) for f in fs] if os.path.isdir(folder) else []


HC_DB = b"SQLite format 3\x00" + bytes(range(256)) * 16

TOP = {
    "names flagged UTF-8 that aren't": ("badutf.zip", bad_names(zbytes([("report.txt", "LDL 104 mg/dL")]))),
    "version needed 9.9": ("ver.zip", version_99(zbytes([("report.txt", "LDL 104 mg/dL")]))),
    "an encrypted Health Connect database": (
        "Health Connect.zip",
        flagged(zbytes([("health_connect_export.db", HC_DB)]), 0x1),
    ),
    "an encrypted WHOOP file": ("whoop.zip", flagged(zbytes([("physiological_cycles.csv", WHOOP_HEAD)]), 0x1)),
    "a damaged Health Connect stream": (
        "Health Connect.zip",
        damaged_stream(zbytes([("health_connect_export.db", HC_DB)]), "health_connect_export.db"),
    ),
}


class OddZipTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_each_is_refused_in_plain_words(self):
        for label, (name, raw) in TOP.items():
            with self.subTest(label=label):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.height_only())
                out, code = helpers.run(home, "add", written(name, raw), check=False)
                self.assertEqual(code, 1, out)
                self.assertNotIn("didn't expect", out.get("error", ""))
                self.assertNotIn("failure", out)
                self.assertEqual(left(home), [])

    def test_an_entry_named_dot_is_left_out(self):
        out, code = helpers.run(self.home, "add", written("dot.zip", zbytes([DOC, (".", "x")])), check=False)
        self.assertEqual(code, 0, out)
        # the document unpacked as "document 1.txt" (round 38, M16); "." named nothing
        self.assertTrue(any(p.endswith("document 1.txt") for p in left(self.home)), left(self.home))

    def test_a_zip_inside_with_bad_names_is_named(self):
        inner = bad_names(zbytes([("report.txt", "HDL 50")]))
        out, code = helpers.run(self.home, "add", written("outer.zip", zbytes([DOC, ("more.zip", inner)])), check=False)
        self.assertEqual(code, 0, out)
        self.assertIn("more.zip", str(out))
        self.assertFalse(any(p.endswith("more.zip") for p in left(self.home)), left(self.home))


if __name__ == "__main__":
    unittest.main()
