"""Round 35, D1-5: a Vitruvian backup one level down in another zip ("Documents.zip" with the backup beside a note)
was unpacked and handed to the agent: details.json, the accepted plans, the archived proposals and any stored document
copy went to the provider as data from a product Vitruvian doesn't know. The same backup added alone is refused. A
backup inside a zip is now left out and named, as alone. Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from vitruvian import unzip
from vitruvian.verbs_add import BACKUP_WHY, EXPORTS


def _backup(home):
    out, code = helpers.run(home, "backup")
    assert code == 0, out
    return out["path"]


class BackupInsideTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        self.work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self.outer = os.path.join(self.work, "Documents.zip")
        with zipfile.ZipFile(self.outer, "w") as z:
            z.write(_backup(self.home), "Documents/Vitruvian backup.zip")
            z.writestr("Documents/visit note.txt", "LDL-C 104 mg/dL")

    def test_it_is_left_out_and_named(self):
        found = unzip.unpack(self.outer, EXPORTS, os.path.join(self.work, "unpacked"))
        self.assertEqual(found.files, ["document 1.txt"])
        self.assertEqual(found.names, {"document 1.txt": "visit note.txt"})
        self.assertIn(("Vitruvian backup.zip", BACKUP_WHY), found.unread)

    def test_add_sends_none_of_it(self):
        out, code = helpers.run(self.home, "add", self.outer)
        self.assertEqual(code, 0, out)
        text = open(os.path.join(self.home, "request.json"), encoding="utf-8").read()
        for name in ("details.json", "vitruvian-backup.json", "plans/", "proposals/"):
            self.assertNotIn(name, text)


if __name__ == "__main__":
    unittest.main()
