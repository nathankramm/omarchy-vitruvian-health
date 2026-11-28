"""The bar icon (D76): md-human (U+F02E6) as a plain Nerd Font glyph on the stock
BarIconButton text path, pulsing only while coaching or importing."""

import os
import re
import unittest

import helpers


def widget():
    with open(os.path.join(helpers.REPO, "qml", "BarWidget.qml"), encoding="utf-8") as f:
        return f.read()


class BarIconTest(unittest.TestCase):
    def test_glyph_is_md_human_on_the_text_path(self):
        text = widget()
        self.assertIn("BarIconButton {", text)
        self.assertIn("text: String.fromCodePoint(0xf02e6)", text)
        self.assertNotIn("iconComponent", text)

    def test_pulse_follows_the_spinning_state_and_style_duration(self):
        text = widget()
        pulsing = re.search(r"readonly property bool pulsing: (.+)", text).group(1)
        self.assertIn("root.face.spinning", pulsing)
        self.assertIn("Style.duration(", pulsing)
        for duration in re.findall(r"duration: (.+)", text):
            self.assertTrue(duration.strip().startswith("Style.duration("), duration)

    def test_no_bundled_drawing_is_left_for_the_bar(self):
        for path in (("qml", "BarGlyph.qml"), ("assets", "bar-glyph.svg"), ("assets", "MDI-LICENSE-Apache-2.0.txt")):
            self.assertFalse(os.path.exists(os.path.join(helpers.REPO, *path)), path)


if __name__ == "__main__":
    unittest.main()
