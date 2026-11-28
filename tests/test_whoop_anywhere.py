"""WHOOP's files never reach the agent, however they come (round 33, M13; widens round 30's M12). A loose
journal_entries.csv went to the agent, so did the four CSVs dropped together, and so did a WHOOP zip with unread
columns zipped inside another zip. A file is WHOOP's by its name or by WHOOP's own header ("Cycle start time"): alone it
is refused with the way on (add the whole export, which Vitruvian reads itself); among others or inside a zip it is
named, never sent. Every export is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_whoop_lookalike import month_zip, renamed

HEADER = b"Cycle start time,Cycle end time,Cycle timezone,Question text,Answered yes,Notes\n"
ROW = b"2026-10-30 07:00:00,2026-10-31 07:00:00,UTC-05:00,Did you drink alcohol?,false,\n"


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.height_only())
    return h


def loose(name, data=HEADER + ROW):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    with open(path, "wb") as f:
        f.write(data)
    return path


def nothing_sent(test, h):
    test.assertFalse(os.path.exists(os.path.join(h, "request.json")))


class LooseTest(unittest.TestCase):
    def test_a_loose_whoop_file_is_refused(self):
        for name in ("journal_entries.csv", "my data.csv"):
            with self.subTest(name=name):
                h = home()
                out, code = helpers.run(h, "add", loose(name))
                self.assertNotEqual(code, 0, out)
                self.assertIn("WHOOP", out.get("error", ""))
                nothing_sent(self, h)

    def test_whoop_files_dropped_together_are_named_not_sent(self):
        h = home()
        paths = [loose(n) for n in ("journal_entries.csv", "physiological_cycles.csv", "sleeps.csv", "workouts.csv")]
        out, _ = helpers.run(h, "add-many", *paths)
        self.assertEqual(len(out.get("not_added") or []), 4, out)
        nothing_sent(self, h)


class NestedTest(unittest.TestCase):
    def test_a_whoop_zip_inside_a_zip_is_never_sent(self):
        h = home()
        inner = renamed(month_zip())
        outer = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "everything.zip")
        with zipfile.ZipFile(outer, "w") as z:
            z.write(inner, "whoop.zip")
            z.writestr("lab.pdf", b"%PDF-1.4\n% a synthetic lab report\n")
        out, _ = helpers.run(h, "add", outer)
        said = str(out)
        self.assertIn("whoop.zip", said)
        folder = os.path.join(h, "add-unpacked")
        sent = [f for _, _, fs in os.walk(h) for f in fs if f.endswith(".csv")]
        self.assertEqual(sent, [], (folder, sent))


if __name__ == "__main__":
    unittest.main()
