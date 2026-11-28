"""WHOOP's files never go to the agent (round 30, M12). With one renamed column, or the files two folders down, the
export was treated as any other zip and all four files, journal_entries.csv included, were unpacked for the agent,
though the README says WHOOP "never goes to your agent". The files are found at any depth, and a zip of WHOOP's files
Vitruvian can't read is refused, never sent. Every export is synthetic."""

import datetime as dt
import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_whoop import wf, write


def month_zip(**kw):
    return write(wf.month(dt.date(2026, 10, 30)), **kw)


def renamed(path):
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "whoop2.zip")
    with zipfile.ZipFile(path) as a, zipfile.ZipFile(out, "w") as b:
        for n in a.namelist():
            head, rest = a.read(n).split(b"\n", 1)
            b.writestr(n, head.replace(b"Cycle start time", b"Cycle start") + b"\n" + rest)
    return out


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.height_only())
    return h


class LookalikeTest(unittest.TestCase):
    def test_a_renamed_column_is_refused_not_sent(self):
        h = home()
        out, code = helpers.run(h, "add", renamed(month_zip()))
        self.assertNotEqual(code, 0, out)
        self.assertIn("isn't read or sent to your agent", out["error"])
        self.assertFalse(os.path.exists(os.path.join(h, "request.json")))

    def test_two_folders_down_is_read(self):
        h = home()
        out, code = helpers.run(h, "add", month_zip(folder="a/b/"))
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(h, "request.json")))


if __name__ == "__main__":
    unittest.main()
