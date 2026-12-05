"""Round 57, item 19: the imports' rules no test failed on when they were gone. A watch its person renamed is known by
its model; a tag too long for any export is refused before it is read whole; a typed note that says RMSSD, or carries
WHOOP's own columns, marks its HRV; a sentence of the experience note naming the body is named; a zip's entry named "."
is never named. Every export, note and zip is synthetic."""

import json
import os
import resource
import subprocess
import tempfile
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
import test_hrv_held as hh
from test_add import check, row, typed, write_proposal
from test_odd_zips import DOC, written, zbytes
from vitruvian import hrv, note_words

# Apple's record of a watch its person renamed: the name is theirs, the model is Apple's
RENAMED = "&lt;&lt;HKDevice: 0x1&gt;, name:Running buddy, manufacturer:Apple Inc., model:Watch, hardware:Watch6,1&gt;"
# a tag far past any export's: read whole it takes its own length in memory, and more
LONG_TAG_MB = 160
# records before it: a tag for every 64 KB the file holds, so it never reads as padding
RECORDS = 4000
# the address space the import is given, well under what reading that tag whole takes: a cap set in its own process,
# where a reading of its peak (wait4's ru_maxrss) takes in the suite's own when the child starts from the suite's pages,
# past 100 MB in a long run of many suites in one process (round 57)
MOST_MB = 384


class WatchModelTest(unittest.TestCase):
    def test_a_watch_its_person_renamed_is_known_by_its_model(self):
        home, _ = hh.imported([hh.watch(hh.DAYS[0], 46, source="Running buddy", device=RENAMED)])
        self.assertEqual(hh.hrv_values(home), [(hh.DAYS[0], 46.0)])
        self.assertIsNone(hh.card(home)["review"])


def long_tag_zip():
    """An export of RECORDS step counts, then a weigh-in that names its source in LONG_TAG_MB megabytes, written a
    megabyte at a time: the records keep it from reading as padding (MOST_BYTES_A_TAG), so only the tag's own length
    can refuse it."""
    path = os.path.join(tempfile.mkdtemp(prefix="zips-", dir=os.environ["VITRUVIAN_HOME"]), "export.zip")
    head = '<?xml version="1.0" encoding="UTF-8"?>\n<HealthData locale="en_US">\n'
    steps = ah.rec(ah.HK + "StepCount", "5000", "2026-10-20 07:00:00 -0500", unit="count")
    head += "".join(f" {steps}\n" for _ in range(RECORDS))
    head += ' <Record type="HKQuantityTypeIdentifierBodyMass" sourceName="'
    tail = '" unit="lb" creationDate="2026-10-20 07:00:00 -0500" startDate="2026-10-20 07:00:00 -0500" '
    tail += 'endDate="2026-10-20 07:00:00 -0500" value="200"/>\n</HealthData>\n'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z, z.open("apple_health_export/export.xml", "w") as f:
        f.write(head.encode())
        for _ in range(LONG_TAG_MB):
            f.write(b"S" * (1024 * 1024))
        f.write(tail.encode())
    return path


def import_capped(path, mb=None):
    """The import's answer, in a home of its own; under `mb` megabytes of address space when given."""

    def cap():
        resource.setrlimit(resource.RLIMIT_AS, (mb << 20, mb << 20))

    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    proc = subprocess.run(
        [os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian"), "import-apple-health", path],
        capture_output=True,
        text=True,
        env=helpers.engine_env(home),
        preexec_fn=cap if mb else None,
        timeout=300,
    )
    return json.loads(proc.stdout or "{}")


class LongTagTest(unittest.TestCase):
    def test_a_tag_longer_than_any_export_is_refused_before_it_is_read_whole(self):
        """Capped at MOST_MB, the import says what it says uncapped: read whole, the tag ran it out of memory first."""
        path = long_tag_zip()
        free = import_capped(path)
        self.assertIn("damaged", free.get("error", ""), free)
        capped = import_capped(path, MOST_MB)
        self.assertEqual(capped, free, f"the import needed more than {MOST_MB} MB to refuse a {LONG_TAG_MB} MB tag")


class TypedHrvTest(unittest.TestCase):
    def marked(self, text):
        """Whether a typed note marks its HRV as RMSSD, and how an hrv_sdnn row from it fares in Review."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        request = typed(home, text)
        write_proposal(home, request["request_id"], [row(1, "hrv_sdnn", "HRV", "61", "ms", date="2026-10-30")])
        out, code = check(home)
        self.assertEqual(code, 0, out)
        got = {r["row"]: r for r in out.get("rows", [])}.get(1, {})
        return request["document"].get("rmssd"), got.get("status"), got.get("reason")

    def test_a_note_that_says_rmssd(self):
        self.assertEqual(self.marked("HRV (RMSSD) 61 ms this morning."), (True, "check", hrv.HELD))

    def test_a_note_in_whoops_own_columns(self):
        self.assertEqual(self.marked("Recovery score 71%. Day strain 14.2. HRV 61 ms."), (True, "check", hrv.HELD))


class NoteTest(unittest.TestCase):
    def test_a_sentence_naming_the_body_is_named(self):
        """Every word of "Knee and hip." is one a note may hold; it names the body, so it is named, never read whole."""
        prof = {"experience": {"level": "3+", "note": "Play basketball. Knee and hip."}}
        self.assertEqual(note_words.named(prof), ["Knee and hip"])


class DotEntryTest(unittest.TestCase):
    def test_an_entry_named_dot_is_never_named(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        out, code = helpers.run(home, "add", written("dot.zip", zbytes([DOC, (".", "x")])), check=False)
        self.assertEqual(code, 0, out)
        self.assertNotIn("not_added", out)
        self.assertNotIn("text", out)


if __name__ == "__main__":
    unittest.main()
