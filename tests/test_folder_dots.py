"""A dot in a folder's name inside a zip keeps the name whole (round 30, D2-10). Each part of a path was cleaned as a
file name, its "extension" cut to 9 characters, so "Results.2026 November complete" lost its words after the dot. A
folder has no extension: it keeps its words, to 80 characters. Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import unzip
from vitruvian.verbs_add import EXPORTS


class DotsTest(unittest.TestCase):
    def test_a_folder_keeps_its_words(self):
        work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(work, "labs.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("Results.2026 November complete/lab.pdf", "%PDF-1.4\n")
        unzip.unpack(path, EXPORTS, os.path.join(work, "unpacked"))
        # the folder's words are read whole, though the agent gets "document 1.pdf" since round 38 (M16)
        with zipfile.ZipFile(path) as z:
            self.assertEqual(unzip._parts(z.infolist()[0].filename), ["Results.2026 November complete", "lab.pdf"])

    def test_a_file_keeps_its_extension(self):
        self.assertEqual(unzip.safe_name("lab results.final.pdf"), "lab results.final.pdf")


if __name__ == "__main__":
    unittest.main()
