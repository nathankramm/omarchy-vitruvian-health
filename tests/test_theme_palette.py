"""The colors Vitruvian paints from the theme (D204): each one the theme's own wherever it clears its ratio against
the window's background, else mixed toward white (a dark theme) or black (a light one) in 5% steps until it does,
the way the attention color always was (D22). The ratios and the mixing here are this file's own."""

import os
import tempfile
import unittest

import helpers
from vitruvian import theme

# stock Omarchy themes' own colors (colors.toml) and [controls] alphas (shell.toml), and two made up
THEMES = {
    "tokyo-night": (
        {"foreground": "#a9b1d6", "background": "#1a1b26", "accent": "#7aa2f7", "red": "#f7768e", "yellow": "#e0af68"},
        {"normal-border-alpha": 0.4, "hover-cursor-fill-alpha": 0.08},
    ),
    "catppuccin-latte": (
        {
            "foreground": "#4c4f69",
            "background": "#eff1f5",
            "accent": "#1e66f5",
            "red": "#d20f39",
            "yellow": "#df8e1d",
            "mode": "light",
        },
        {"normal-border-alpha": 0.4},
    ),
    "flexoki-light": (
        {
            "foreground": "#100F0F",
            "background": "#FFFCF0",
            "accent": "#205EA6",
            "red": "#D14D41",
            "yellow": "#D0A215",
            "mode": "light",
        },
        {"normal-border-alpha": 0.4},
    ),
    "white": (
        {"foreground": "#000000", "background": "#ffffff", "accent": "#6e6e6e", "red": "#a00000", "yellow": "#806000"},
        {},
    ),
    "gruvbox": (
        {"foreground": "#d4be98", "background": "#282828", "accent": "#7daea3", "red": "#ea6962", "yellow": "#d8a657"},
        {"normal-border-alpha": 0.4, "hover-cursor-fill-alpha": 0.08},
    ),
    # every role already clears: nothing may move
    "clear": (
        {"foreground": "#ffffff", "background": "#000000", "accent": "#8d8d8d", "red": "#ff6060", "yellow": "#ffd000"},
        {"normal-border-alpha": 0.5},
    ),
    # no foreground, background or accent: color7, color0 and color4 stand in, as the shell reads them
    "numbered": (
        {"color0": "#202020", "color7": "#b0b0b0", "color4": "#5070c0", "color1": "#c04040", "red": "#ff7070"},
        {},
    ),
}
HINT, BORDER, LINK = 0.45, 0.4, 0.08


def rgb(h):
    return [int(h[i : i + 2], 16) for i in (1, 3, 5)]


def luminance(h):
    out = []
    for v in rgb(h):
        v /= 255
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def ratio(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def blend(under, over, share):
    return "#" + "".join(f"{round(u + (o - u) * share):02x}" for u, o in zip(rgb(under), rgb(over), strict=True))


def write_theme(colors, controls):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    with open(os.path.join(folder, "colors.toml"), "w", encoding="utf-8") as f:
        f.write("".join(f'{k} = "{v}"\n' for k, v in colors.items()))
    if controls:
        with open(os.path.join(folder, "shell.toml"), "w", encoding="utf-8") as f:
            f.write("[controls]\n" + "".join(f"{k} = {v}\n" for k, v in controls.items()))
    return folder


def surfaces(colors, controls):
    """The theme's own: what each role is before any nudge, and what it must clear against."""
    fg = (colors.get("foreground") or colors["color7"]).lower()
    bg = (colors.get("background") or colors["color0"]).lower()
    accent = (colors.get("accent") or colors["color4"]).lower()
    urgent = (colors.get("red") or colors["color1"]).lower()
    tint = blend(bg, fg, controls.get("hover-cursor-fill-alpha", LINK))
    return {
        # role: (the theme's own, the ratio, the surfaces)
        "hint": (blend(bg, fg, HINT), 3.0, [bg]),
        "border": (blend(bg, fg, controls.get("normal-border-alpha", BORDER)), 3.0, [bg]),
        "link": (accent, 4.5, [bg, tint]),
        "on_accent": (bg, 4.5, [accent]),
        "urgent": (urgent, 4.5, [bg]),
    }


class PaletteTest(unittest.TestCase):
    def palettes(self):
        for name, (colors, controls) in THEMES.items():
            got = theme.palette({"VITRUVIAN_THEME_DIR": write_theme(colors, controls)})
            yield name, colors, controls, {k: v.lower() for k, v in got.items() if k != "attention_cue"}

    def test_every_role_clears_its_ratio(self):
        for name, colors, controls, got in self.palettes():
            for role, (_, need, against) in surfaces(colors, controls).items():
                for surface in against:
                    with self.subTest(theme=name, role=role, surface=surface):
                        self.assertGreaterEqual(ratio(got[role], surface), need)

    def test_the_themes_own_where_it_already_clears(self):
        for name, colors, controls, got in self.palettes():
            for role, (own, need, against) in surfaces(colors, controls).items():
                if all(ratio(own, s) >= need for s in against):
                    with self.subTest(theme=name, role=role):
                        self.assertEqual(got[role], own)

    def test_a_clear_theme_keeps_every_color(self):
        colors, controls = THEMES["clear"]
        got = theme.palette({"VITRUVIAN_THEME_DIR": write_theme(colors, controls)})
        self.assertIs(got.pop("attention_cue"), False)
        self.assertEqual(
            {k: v.lower() for k, v in got.items()},
            {
                "attention": "#ffd000",
                "hint": "#737373",
                "border": "#808080",
                "link": "#8d8d8d",
                "on_accent": "#000000",
                "urgent": "#ff6060",
            },
        )

    def test_a_nudge_stops_at_the_first_step_that_clears(self):
        """Toward white on a dark theme and black on a light one, 5% at a time, never a step more (D22)."""
        nudged = 0
        for name, colors, controls, got in self.palettes():
            dark = colors.get("mode") != "light" and luminance(colors.get("background") or colors["color0"]) < 0.5
            for role, (own, need, against) in surfaces(colors, controls).items():
                if all(ratio(own, s) >= need for s in against):
                    continue
                target = "#ffffff" if dark else "#000000"
                if role == "on_accent":
                    # a label goes to the end on its own side of the accent, unless only the other end clears
                    accent = against[0]
                    ends = ["#ffffff", "#000000"] if luminance(own) > luminance(accent) else ["#000000", "#ffffff"]
                    target = ends[1] if ratio(ends[0], accent) < need <= ratio(ends[1], accent) else ends[0]
                steps = [blend(own, target, k / 20) for k in range(21)]
                first = next((k for k, c in enumerate(steps) if all(ratio(c, s) >= need for s in against)), 20)
                with self.subTest(theme=name, role=role):
                    self.assertEqual(got[role], steps[first])
                nudged += 1
        self.assertGreater(nudged, 10, "the stock themes nudge something")

    def test_the_attention_color_is_unchanged(self):
        for name, colors, controls, got in self.palettes():
            with self.subTest(theme=name):
                env = {"VITRUVIAN_THEME_DIR": write_theme(colors, controls)}
                self.assertEqual(got["attention"], theme.attention(env)["attention"].lower())

    def test_a_warning_is_never_fainter_than_a_hint(self):
        """Round 40, F-2: last-horizon's yellow, a dark mauve, was lifted only to 4.57:1 while dim text read 9.45:1, so
        every refusal and the doctor line looked disabled. It reaches the dim text's contrast now."""
        last_horizon = {"accent": "#b59790", "background": "#0c0b0c", "foreground": "#FAFCFB", "yellow": "#6B5E73"}
        got = theme.attention({"VITRUVIAN_THEME_DIR": write_theme(last_horizon, {})})
        dim = blend("#0c0b0c", "#fafcfb", 0.7)
        self.assertGreaterEqual(ratio(got["attention"], "#0c0b0c"), ratio(dim, "#0c0b0c"))
        tokyo = theme.attention({"VITRUVIAN_THEME_DIR": write_theme(THEMES["tokyo-night"][0], {})})
        self.assertEqual((tokyo["attention"], tokyo["attention_cue"]), ("#e0af68", False))

    def test_a_numbered_theme_reads_its_own_background_and_yellow(self):
        """Round 38, F-6: a light theme of color0–color15 alone got the default yellow, held to the dark default."""
        light = {
            "color0": "#fbf1c7",
            "color1": "#cc241d",
            "color3": "#d79921",
            "color4": "#458588",
            "color7": "#3c3836",
        }
        got = theme.attention({"VITRUVIAN_THEME_DIR": write_theme(light, {})})["attention"]
        self.assertGreaterEqual(ratio(got, "#fbf1c7"), 4.5)
        steps = [blend("#d79921", "#000000", k / 20) for k in range(21)]
        self.assertEqual(got.lower(), next(c for c in steps if ratio(c, "#fbf1c7") >= 4.5))

    def test_urgent_is_the_files_last_red_or_color1(self):
        """Commons/Color.qml takes whichever of the two comes last."""
        colors, controls = THEMES["numbered"]
        got = theme.palette({"VITRUVIAN_THEME_DIR": write_theme(colors, controls)})
        own_ok = ratio("#ff7070", "#202020") >= 4.5
        self.assertTrue(own_ok)
        self.assertEqual(got["urgent"], "#ff7070")

    def test_no_theme_starts_from_the_shells_own_colors(self):
        """Commons/Color.qml's defaults, and Style.qml's 40% edge, which falls short and is nudged."""
        got = theme.palette({"VITRUVIAN_THEME_DIR": "/nonexistent"})
        own = blend("#101315", "#cacccc", 0.4)
        self.assertLess(ratio(own, "#101315"), 3.0)
        self.assertEqual(
            got["border"],
            next(c for c in (blend(own, "#ffffff", k / 20) for k in range(21)) if ratio(c, "#101315") >= 3.0),
        )
        self.assertEqual((got["link"], got["on_accent"]), ("#cacccc", "#101315"))

    def test_the_card_and_the_theme_verb_answer_the_same_colors(self):
        home = helpers.new_home()
        card, _ = helpers.run(home, "card")
        verb, _ = helpers.run(home, "theme")
        self.assertEqual(
            set(card["theme"]), {"attention", "attention_cue", "hint", "border", "link", "on_accent", "urgent"}
        )
        self.assertEqual({k: verb[k] for k in card["theme"]}, card["theme"])


class PaintedTest(unittest.TestCase):
    """The QML paints the engine's colors where it has them, and the theme's own before a first card."""

    def text(self, *parts):
        with open(os.path.join(helpers.REPO, *parts), encoding="utf-8") as f:
            return f.read()

    def test_each_component_reads_its_window(self):
        for name, uses in (
            ("VField.qml", ("root.paint.border", "root.paint.hint")),
            ("VTextBox.qml", ("root.paint.border", "root.paint.hint")),
            ("VButton.qml", ("root.paint.border", "root.paint.on_accent", "root.paint.link", "root.paint.urgent")),
            ("VLink.qml", ("root.paint.link",)),
        ):
            qml = self.text("qml", name)
            self.assertIn("readonly property var paint: Palette.of(root)", qml, name)
            for use in uses:
                self.assertIn(use, qml, name)

    def test_the_window_and_the_dropdown_name_the_colors(self):
        self.assertIn(
            "readonly property var vitruvianTheme: root.card ? root.card.theme : null", self.text("qml", "Panel.qml")
        )
        self.assertIn("vitruvianTheme: root.card ? root.card.theme : null", self.text("qml", "BarWidget.qml"))
        self.assertIn("property var vitruvianTheme: null", self.text("qml", "BarDropdown.qml"))
        self.assertIn("p.vitruvianTheme", self.text("qml", "palette.js"))


if __name__ == "__main__":
    unittest.main()
