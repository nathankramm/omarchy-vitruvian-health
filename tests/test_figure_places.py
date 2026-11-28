"""Where each figure appears (D78, D79): md-human in the window header, large option 6 only on the
onboarding welcome, none in the hover card or the dropdown."""

import os
import subprocess
import sys
import unittest

import helpers
from vitruvian import pdf_type

GLYPH = "String.fromCodePoint(0xf02e6)"
LARGE = "vitruvian-large.png"


def qml(*path):
    with open(os.path.join(helpers.REPO, "qml", *path), encoding="utf-8") as f:
        return f.read()


class FigurePlacesTest(unittest.TestCase):
    def test_window_header_shows_the_bar_glyph(self):
        header = qml("Panel.qml").split("id: header", 1)[1].split("Repeater {", 1)[0]
        self.assertIn(GLYPH, header)
        self.assertIn('text: "Vitruvian"', header)

    def test_large_figure_only_on_the_onboarding_welcome(self):
        onboarding = qml("views", "Onboarding.qml")
        self.assertIn(f'"../../assets/{LARGE}"', onboarding)
        self.assertIn('visible: root.step === "height" && room >=', onboarding)
        self.assertTrue(os.path.isfile(os.path.join(helpers.REPO, "assets", LARGE)))
        for folder in ("qml", os.path.join("qml", "views")):
            for name in os.listdir(os.path.join(helpers.REPO, folder)):
                if name.endswith(".qml") and name != "Onboarding.qml":
                    self.assertNotIn(LARGE, qml(os.path.relpath(os.path.join(folder, name), "qml")), name)

    def test_hover_card_and_dropdown_show_no_figure(self):
        for name in ("QuickView.qml", "BarDropdown.qml"):
            text = qml(name)
            for figure in (GLYPH, LARGE, "Figure {", "Image {"):
                self.assertNotIn(figure, text, name)

    def test_the_old_figure_component_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(helpers.REPO, "qml", "Figure.qml")))


NERD_FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"


class PlanMarkTest(unittest.TestCase):
    """D188: the plan PDF's mark is the same glyph, md-human, not a figure of its own."""

    @unittest.skipUnless(os.path.isfile(NERD_FONT), "needs the JetBrainsMono Nerd Font")
    def test_the_outline_is_the_fonts_own(self):
        tool = os.path.join(helpers.REPO, "tools", "mark_from_font.py")
        out = subprocess.run(
            [sys.executable, "-B", tool, NERD_FONT, "f02e6"], capture_output=True, text=True, check=True
        )
        got = dict(line.split("=", 1) for line in out.stdout.splitlines())
        self.assertEqual(got["path"], pdf_type.MARK_PATH)
        self.assertEqual(got["box"], " ".join(str(n) for n in pdf_type.MARK_BOX))

    def test_its_license_ships_and_the_notice_names_it(self):
        with open(os.path.join(helpers.REPO, "assets", "Apache-2.0.txt"), encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("Apache License\nVersion 2.0, January 2004"))
        with open(os.path.join(helpers.REPO, "NOTICE"), encoding="utf-8") as f:
            notice = f.read()
        for words in (
            "md-human",
            "Material Design Icons",
            "Pictogrammers",
            "Apache License 2.0",
            "assets/Apache-2.0.txt",
        ):
            self.assertIn(words, notice.replace("\n", " "))


if __name__ == "__main__":
    unittest.main()
