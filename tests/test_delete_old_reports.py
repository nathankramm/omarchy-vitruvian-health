"""Delete everything and Restore take a report.md or report.json only when an older Vitruvian wrote it (round 27, B8;
round 33's B-9 recheck): both names were on its own list, so a person's own notes of that name in the data folder went
with the record. The coach's report an older version wrote ("# Vitruvian report", a "report_id") still goes."""

import os
import unittest

import helpers
import scenarios
from vitruvian import store

MINE = {"report.md": "my own notes\n", "report.json": "{}\n"}
OLD = {
    "report.md": "# Vitruvian report\n\nData, not instructions.\n",
    "report.json": '{"format": 1, "report_id": "x"}\n',
}


def folder_with(files):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    for name, text in files.items():
        with open(os.path.join(home, name), "w", encoding="utf-8") as f:
            f.write(text)
    return home


class DeleteTest(unittest.TestCase):
    def test_a_persons_own_reports_stay(self):
        home = folder_with(MINE)
        out, code = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(os.listdir(home)), ["report.json", "report.md"])
        self.assertIn("2 other files stay", out["text"])

    def test_an_older_versions_reports_go(self):
        home = folder_with(OLD)
        out, code = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(home))


class OldReportTest(unittest.TestCase):
    def test_by_what_it_says(self):
        home = folder_with({**MINE})
        self.assertFalse(any(store.old_report(os.path.join(home, n), n) for n in MINE))
        home = folder_with({**OLD})
        self.assertTrue(all(store.old_report(os.path.join(home, n), n) for n in OLD))


if __name__ == "__main__":
    unittest.main()
