"""Round 35, D2-6: any file named workouts.csv or journal_entries.csv was taken for WHOOP's, so a zip of lab reports
that also held another app's workouts.csv was refused whole, with "Export it again in the WHOOP app", to a person who
may own no WHOOP. A file is WHOOP's by WHOOP's own header ("Cycle start time"); only physiological_cycles.csv, a name
no other app uses, is WHOOP's by its name alone. WHOOP's own files are still never sent. Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_whoop_anywhere import HEADER, ROW, loose
from vitruvian import whoop

OTHER = b"title,start_time,exercise_title,weight_kg,reps\nPush,2026-11-10 07:00,Bench Press,60,8\n"


def checkup(name):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "checkup.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("labs 2026-11-10.txt", "LDL-C 104 mg/dL")
        z.writestr(name, OTHER)
    return path


class NamesAloneTest(unittest.TestCase):
    def test_another_apps_file_of_that_name_is_no_whoop_file(self):
        for name in ("workouts.csv", "journal_entries.csv", "sleeps.csv"):
            with self.subTest(name=name):
                self.assertFalse(whoop.is_own(loose(name, OTHER)))
                self.assertFalse(whoop.looks_like(checkup(name)))

    def test_a_zip_of_labs_beside_one_is_sent(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add", checkup("workouts.csv"))
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(home, "request.json")))

    def test_whoops_own_still_are(self):
        for name in ("workouts.csv", "journal_entries.csv", "sleeps.csv", "physiological_cycles.csv"):
            with self.subTest(name=name):
                self.assertTrue(whoop.is_own(loose(name, HEADER + ROW)))
        self.assertTrue(whoop.is_own(loose("physiological_cycles.csv", OTHER)))


if __name__ == "__main__":
    unittest.main()
