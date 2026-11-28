"""A document over 100 MB is refused, alone or dropped among others (round 27, D5). A direct Add or a drop of several
files had no size limit: the file was copied whole into the folder and read whole by the agent. A health document is a
few pages; the line says to add the pages with the results. An export's zip keeps the importer's own limits. Every
file is synthetic and sparse."""

import os
import tempfile
import unittest

import helpers
import scenarios
from vitruvian import verbs_add


def sparse(name, size):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)
    with open(path, "wb") as f:
        f.truncate(size)
    return path


class SizeTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_a_large_document_alone(self):
        got, code = helpers.run(self.home, "add", sparse("scan.pdf", verbs_add.MOST_DOC_BYTES + 1))
        self.assertEqual(code, 1, got)
        self.assertEqual(got["error"], verbs_add.TOO_LARGE)
        self.assertFalse(os.path.isdir(os.path.join(self.home, "docs")))

    def test_a_large_document_among_others(self):
        big = sparse("scan.pdf", verbs_add.MOST_DOC_BYTES + 1)
        small = sparse("lab.pdf", 2048)
        got, _ = helpers.run(self.home, "add-many", big, small)
        self.assertIn("scan.pdf (over 100 MB: add the pages with your results)", got.get("text") or got.get("error"))


if __name__ == "__main__":
    unittest.main()
