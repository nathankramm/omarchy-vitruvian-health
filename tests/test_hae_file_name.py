"""Health Auto Export's own file name, "HealthAutoExport-<first day>-<last day>.json" (round 78, item 102): Add's list
shows it as a health file, its first bytes unread; the name alone never makes Vitruvian read a file as the app's."""

import os
import sys
import tempfile
import unittest

import helpers

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

NAMED = "HealthAutoExport-2026-10-01-2026-10-30.json"
NOT_THE_APPS = '{"note": "not a Health Auto Export file"}'


def folder_with(names_and_texts):
    downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    for name, text in names_and_texts.items():
        with open(os.path.join(downloads, name), "w", encoding="utf-8") as f:
            f.write(text)
    return downloads


def listed(downloads):
    out, _ = helpers.run(helpers.new_home(), "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
    return [d["name"] for d in out["docs"]]


class FileNameTest(unittest.TestCase):
    def test_the_apps_name_is_listed_before_its_bytes_are_read(self):
        downloads = folder_with({NAMED: NOT_THE_APPS, "HealthAutoExport-2026-10-01-2026-10-30 (1).json": "{"})
        self.assertEqual(sorted(listed(downloads)), sorted([NAMED, "HealthAutoExport-2026-10-01-2026-10-30 (1).json"]))

    def test_other_names_go_by_their_bytes(self):
        names = ("HealthAutoExport-notes.json", "HealthAutoExport-2026-10-01.json", "healthautoexport-x.json")
        downloads = folder_with(dict.fromkeys(names, NOT_THE_APPS))
        self.assertEqual(listed(downloads), [])

    def test_the_name_alone_never_reads_it_as_the_apps(self):
        """Add asks to send it on as a document, and the import refuses it: only the app's bytes make it the app's."""
        downloads = folder_with({NAMED: NOT_THE_APPS})
        path = os.path.join(downloads, NAMED)
        home = helpers.new_home()
        asked, _ = helpers.run(home, "add-ask", path, check=False)
        self.assertNotEqual(asked.get("kind"), "import", asked)
        self.assertNotIn("Import", asked.get("title", ""), asked)
        out, code = helpers.run(home, "import-health-auto-export", path, check=False)
        self.assertNotEqual(code, 0, out)

    def test_the_apps_own_file_under_its_name_is_listed_and_imported(self):
        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        hf.summary_month(hf.dt.date(2026, 10, 30)).write(os.path.join(downloads, NAMED))
        self.assertEqual(listed(downloads), [NAMED])
        asked, _ = helpers.run(helpers.new_home(), "add-ask", os.path.join(downloads, NAMED))
        self.assertEqual(asked["kind"], "import", asked)


if __name__ == "__main__":
    unittest.main()
