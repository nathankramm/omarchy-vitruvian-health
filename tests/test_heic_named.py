"""An iPhone photo (HEIC) is named, never left out without a word (round 33, G-12). Add a document asks for a photo
of paper, and an iPhone saves its photos as HEIC, which neither Vitruvian nor an agent reads: the Downloads list left
the file out and said nothing, and only a drop gave a reason. The list now says how many it left out and the way on,
and so does Add on one. Every file is synthetic."""

import os
import tempfile
import unittest

import helpers
import scenarios
from vitruvian import views_add


def downloads(*names):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    for name in names:
        if name.endswith(".pdf"):
            helpers.write_pdf(os.path.join(folder, name))
            continue
        with open(os.path.join(folder, name), "wb") as f:
            f.write(b"x")
    return folder


class HeicTest(unittest.TestCase):
    def test_the_list_names_them_and_the_way_on(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        folder = downloads("IMG_4411.HEIC", "IMG_4412.heic", "lab.pdf")
        got, _ = helpers.run(home, "recent-docs", env={"VITRUVIAN_DOWNLOADS": folder})
        self.assertEqual([d["name"] for d in got["docs"]], ["lab.pdf"])
        self.assertIn("2 iPhone photos (HEIC) aren't listed.", got["unlisted"])
        self.assertIn("Most Compatible", got["unlisted"])

    def test_add_says_the_same(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(downloads("IMG_4411.HEIC"), "IMG_4411.HEIC")
        got, code = helpers.run(home, "add", path)
        self.assertEqual(code, 1)
        self.assertEqual(got["error"], "This is an iPhone photo (HEIC). " + views_add.HEIC_WAY)


if __name__ == "__main__":
    unittest.main()
