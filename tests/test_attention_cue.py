"""Round 37, R30-F-5: on Solitude, Vantablack and White the theme's yellow is a gray as light or dark as its text, so a
line in the attention color read as any other line. The colors stay the theme's own (D204); where the attention color
is a gray under 3:1 from the text (WCAG 2.2 G183: color alone tells words apart only at 3:1), the card says
`attention_cue` and the window sets those lines in bold too. The themes here are synthetic, built in code; the stock
themes are read where Omarchy is installed."""

import os
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian import theme

STOCK = "/usr/share/omarchy/themes"
GRAY = {"background": "#000000", "foreground": "#ffffff", "yellow": "#cecece", "red": "#a4a4a4", "accent": "#8d8d8d"}
GRAY_LIGHT = {"background": "#ffffff", "foreground": "#000000", "yellow": "#4a4a4a", "red": "#2a2a2a", "mode": "light"}
# last-horizon's muted purple, far darker than its text and fainter than its dim text
MUTED = {"background": "#2b2d33", "foreground": "#fafcfb", "yellow": "#6b5e73", "red": "#c38b7b"}
# a gray 3.45:1 from its white text, fainter than its dim text
GRAY_FAR = {"background": "#000000", "foreground": "#ffffff", "yellow": "#8a8a8a"}
COLORFUL = {"background": "#1a1b26", "foreground": "#a9b1d6", "yellow": "#e0af68", "red": "#f7768e"}


def theme_dir(colors):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    with open(os.path.join(folder, "colors.toml"), "w", encoding="utf-8") as f:
        for key, value in colors.items():
            f.write(f'{key} = "{value}"\n')
    return folder


def cue(colors):
    return theme.attention({"VITRUVIAN_THEME_DIR": theme_dir(colors)})["attention_cue"]


class CueTest(unittest.TestCase):
    def test_a_gray_attention_near_the_text_needs_the_cue(self):
        self.assertTrue(cue(GRAY))
        self.assertTrue(cue(GRAY_LIGHT))

    def test_a_color_needs_none(self):
        self.assertFalse(cue(COLORFUL))

    def test_a_color_lifted_near_its_text_needs_it(self):
        """Round 40, F-2: a warning fainter than dim text (last-horizon's mauve, a far gray) is lifted to the dim
        text's contrast; lifted, it is a gray near the text, so its lines are set in bold too."""
        self.assertTrue(cue(MUTED))
        self.assertTrue(cue(GRAY_FAR))

    def test_the_card_and_the_theme_verb_carry_it(self):
        home = helpers.new_home()
        env = {"VITRUVIAN_THEME_DIR": theme_dir(GRAY)}
        card, _ = helpers.run(home, "card", env=env)
        self.assertIs(card["theme"]["attention_cue"], True)
        verb, _ = helpers.run(home, "theme", env=env)
        self.assertIs(verb["attention_cue"], True)
        self.assertIs(helpers.run(home, "card")[0]["theme"]["attention_cue"], False)

    @unittest.skipUnless(os.path.isdir(STOCK), "needs Omarchy's stock themes")
    def test_every_stock_theme(self):
        flagged = sorted(
            name
            for name in os.listdir(STOCK)
            if os.path.isfile(os.path.join(STOCK, name, "colors.toml"))
            and theme.attention({"VITRUVIAN_THEME_DIR": os.path.join(STOCK, name)})["attention_cue"]
        )
        self.assertEqual(flagged, ["last-horizon", "solitude", "vantablack", "white"])


# every painted line in the attention color, and how many of them are bold
BOLD = """
        { wait: "Plan" },
        1500,
        function () {
            var att = panel.card.theme.attention, n = 0, bold = 0;
            rig.each(rig.view(), function (it) {
                if (typeof it.text !== "string" || !it.text || it.font === undefined || it.color === undefined) return;
                if (!rig.shownChain(it) || !Qt.colorEqual(it.color, att)) return;
                n += 1;
                if (it.font.bold) bold += 1;
            });
            rig.say("lines", n);
            rig.say("bold", bold);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_a_gray_theme_sets_the_attention_lines_in_bold(self):
        m = journey(sample(), "plan", BOLD, env={"VITRUVIAN_THEME_DIR": theme_dir(GRAY)})
        self.assertGreater(int(m["lines"]), 0, m)
        self.assertEqual(m["bold"], m["lines"])

    def test_a_colorful_theme_leaves_them_as_they_were(self):
        m = journey(sample(), "plan", BOLD, env={"VITRUVIAN_THEME_DIR": theme_dir(COLORFUL)})
        self.assertGreater(int(m["lines"]), 0, m)
        self.assertEqual(m["bold"], "0")


if __name__ == "__main__":
    unittest.main()
