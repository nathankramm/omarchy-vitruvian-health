"""Round 39's false refusals: under a shoulder's limit the depth rule (round 38, H2) refused workarounds that spare the
shoulder, "keeping the left shoulder out of its deep range" (bench P8's first try) and "… stays out of the overhead
range" (three hand-fixed plans). A part kept or staying out of its end range is spared now; depth pushed into the part
is still refused. Every plan line is synthetic."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import limit_sides

SPARING = (
    "the floor stops the elbows early, keeping the left shoulder out of its deep range",
    "light weight, stop just below shoulder height: the left arm stays out of the overhead range",
    "press straight out from the chest, hands below shoulder height, keeping the left shoulder out of the "
    "overhead range",
    "pull to chin height with the elbows below the shoulders, so the left arm stays out of the overhead position",
    "hold the right knee out of its deep end range",
)
INTO_IT = (
    "Explode out of the deep squat",
    "Keep exploding out of the deep position",
    "Keep the shoulder moving out of the overhead range and back into it",
    "keeping the left shoulder out of the way, press overhead",
    "go deep, past parallel",
    "the left arm stays out of it at first, then presses overhead",
    "keeping the left shoulder out of trouble, then press to the overhead position",
)


class KeptOutTest(unittest.TestCase):
    def test_a_part_kept_out_of_its_end_range_is_spared(self):
        for line in SPARING:
            with self.subTest(line=line):
                self.assertEqual(limit_sides.depth_words(line), [])
                self.assertEqual(limit_sides.check_depth({"workaround": line}, "Floor press", ["shoulder"]), [])

    def test_depth_into_the_part_is_still_refused(self):
        for line in INTO_IT:
            with self.subTest(line=line):
                self.assertTrue(limit_sides.depth_words(line))


if __name__ == "__main__":
    unittest.main()
