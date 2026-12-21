"""Health Auto Export's own file name, "HealthAutoExport-<first day>-<last day>.json" (round 78, item 102): the name
alone never makes Vitruvian read a file as the app's, and the app's own file under it is imported. Add a document lists
no folder since round 79 (item 111), so no name is read for a list."""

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


class FileNameTest(unittest.TestCase):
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

    def test_the_apps_own_file_under_its_name_is_imported(self):
        downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        hf.summary_month(hf.dt.date(2026, 10, 30)).write(os.path.join(downloads, NAMED))
        asked, _ = helpers.run(helpers.new_home(), "add-ask", os.path.join(downloads, NAMED))
        self.assertEqual(asked["kind"], "import", asked)


if __name__ == "__main__":
    unittest.main()
