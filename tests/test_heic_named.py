"""An iPhone photo (HEIC) is named, never refused without a word (round 33, G-12). Add a document asks for a photo of
paper, and an iPhone saves its photos as HEIC, which neither Vitruvian nor an agent reads: a drop or a file chosen says
so and gives the way on. (Add lists no folder since round 79, item 111, so no list counts them.) Every file is
synthetic."""

import os
import tempfile
import unittest

import helpers
import scenarios

HEIC_WAY = (
    "Vitruvian can't read HEIC. Take the photo again with Settings › Camera › Formats › Most Compatible, or take a "
    "screenshot of it, and add that."
)


class HeicTest(unittest.TestCase):
    def test_add_says_what_it_is_and_the_way_on(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "IMG_4411.HEIC")
        with open(path, "wb") as f:
            f.write(b"x")
        got, code = helpers.run(home, "add", path)
        self.assertEqual(code, 1)
        self.assertEqual(got["error"], "This is an iPhone photo (HEIC). " + HEIC_WAY)


if __name__ == "__main__":
    unittest.main()
