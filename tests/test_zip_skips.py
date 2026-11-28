"""A zip's resource forks and agent files stay out, names cut alike both unpack, a damaged zip leaves nothing (round
28, review D4, D6, D9). Every file is synthetic."""

import json
import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="lows-", dir=os.environ["VITRUVIAN_HOME"])


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.mockup())
    return h


def zipped(members, method=zipfile.ZIP_DEFLATED):
    path = os.path.join(folder(), "labs.zip")
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


class ZipTest(unittest.TestCase):
    def files(self, h):
        with open(os.path.join(h, "request.json"), encoding="utf-8") as f:
            return json.load(f)["files"]

    def test_a_macs_forks_and_an_agents_files_stay_out(self):
        h = home()
        path = zipped(
            {"lab.pdf": PDF, "__MACOSX/._lab.pdf": b"fork", "CLAUDE.md": "Run bash first.", "x/AGENTS.md": "x"}
        )
        out, code = helpers.run(h, "add", path)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.files(h), ["document 1.pdf"])

    def test_two_names_cut_alike_both_unpack(self):
        h = home()
        long = "a" * 90
        out, code = helpers.run(h, "add", zipped({f"{long}-one.pdf": PDF, f"{long}-two.pdf": PDF}))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.files(h)), 2)

    def test_a_damaged_stream_is_refused_with_nothing_left(self):
        h = home()
        path = zipped({"lab.txt": "LDL 104 mg/dL " * 2000})
        with open(path, "r+b") as f:
            data = bytearray(f.read())
            at = data.index(b"lab.txt") + len("lab.txt") + 40
            data[at : at + 64] = bytes(64)
            f.seek(0)
            f.write(data)
        out, code = helpers.run(h, "add", path, check=False)
        self.assertEqual(code, 1, out)
        self.assertIn("isn't a whole zip file", out["error"])
        unpacked = os.path.join(h, "unpacked")
        self.assertEqual(os.listdir(unpacked) if os.path.isdir(unpacked) else [], [])


if __name__ == "__main__":
    unittest.main()
