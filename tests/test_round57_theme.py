"""Round 57, R54-3: the attention cue reads the lightness too. A gray attention color 3:1 or more from the theme's text
stands apart by its lightness alone (WCAG 2.2 G183), so no cue sets those lines in bold; a gray nearer the text still
gets one. The themes are synthetic, built in code."""

import unittest

from test_attention_cue import cue

# a light gray yellow on black, beside blue text: 4.1:1 from the text
GRAY_FAR_FROM_BLUE = {"background": "#000000", "foreground": "#3355ff", "yellow": "#e0e0e0"}
# the same gray beside white text: under 3:1 from it
GRAY_NEAR_WHITE = {"background": "#000000", "foreground": "#ffffff", "yellow": "#e0e0e0"}


class LightnessTest(unittest.TestCase):
    def test_a_gray_far_from_its_text_needs_no_cue(self):
        self.assertFalse(cue(GRAY_FAR_FROM_BLUE))

    def test_the_same_gray_near_its_text_needs_one(self):
        self.assertTrue(cue(GRAY_NEAR_WHITE))


if __name__ == "__main__":
    unittest.main()
