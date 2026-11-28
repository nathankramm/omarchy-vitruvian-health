"""An 8-digit theme color is read for its first six (round 24, F14). A light theme writing its background as
"#f5f5f5ff" was read as having none, so the attention yellow was held to a dark default and painted at 1.40:1 on the
light background. The alpha is set aside and the yellow is held to the background the theme has. The theme is
synthetic."""

import os
import tempfile
import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import theme


def env_with(background, yellow="#f0e442"):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    with open(os.path.join(folder, "colors.toml"), "w", encoding="utf-8") as f:
        f.write(f'mode = "light"\nbackground = "{background}"\nforeground = "#202020"\nyellow = "{yellow}"\n')
    return {"VITRUVIAN_THEME_DIR": folder, "HOME": folder}


class AlphaTest(unittest.TestCase):
    def test_an_eight_digit_background_holds_the_yellow(self):
        got = theme.attention(env_with("#f5f5f5ff"))["attention"]
        self.assertGreaterEqual(theme.contrast(got, "#f5f5f5"), theme.TEXT_RATIO, got)

    def test_six_digits_read_as_before(self):
        self.assertEqual(theme.attention(env_with("#f5f5f5ff")), theme.attention(env_with("#f5f5f5")))


if __name__ == "__main__":
    unittest.main()
