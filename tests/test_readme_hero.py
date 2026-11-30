"""The README opens with its hero (round 53, D463): one <picture>, the dark drawing under a dark color scheme and the
light one otherwise, each 1600 x 560 drawn at twice its size on a transparent page, with no metadata and under 500 KB.
Each is the drawing the owner approved, in the inks of tools/readme_hero.py, which draws its figure in the same place
and its every line on the same baseline in any face; its --check compares the pixels themselves."""

import os
import sys
import tempfile
import unittest

import helpers
import test_export_pdf

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))

import readme_hero  # noqa: E402

PICTURE = (
    "<picture>\n"
    '<source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.png">\n'
    '<img src="docs/readme/hero-light.png" width="840" alt="Vitruvian. Da Vinci drew the ideal man in 1490. Vitruvian'
    ' measures you against yours. An Omarchy plugin, free and open source.">\n'
    "</picture>\n"
)
SIZE = (readme_hero.WIDTH * readme_hero.SCALE, readme_hero.HEIGHT * readme_hero.SCALE)
MAX_BYTES = 500 * 1024


def readme():
    with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
        return f.read()


def shipped(scheme):
    return readme_hero.SHIPPED.format(scheme)


def inked(alpha, width, rows, x):
    return any(alpha[y * width + x] for y in rows)


def figure_box(path):
    """(left, top, right, bottom) of the ink in the figure's square, in the drawing's pixels."""
    width, _, px = readme_hero.pixels(path)
    alpha = px[3::4]
    x0, y0, size = (v * readme_hero.SCALE for v in readme_hero.FIGURE)
    rows = [y for y in range(y0, y0 + size) if any(alpha[y * width + x0 : y * width + x0 + size])]
    cols = [x for x in range(x0, x0 + size) if any(alpha[y * width + x] for y in rows)]
    return cols[0], rows[0], cols[-1], rows[-1]


def baselines(path):
    """Where each line's first glyph stands, in the drawing's pixels: the row under its last full row of ink. The
    first glyphs (V, D, V, A) sit flat on the baseline in any face."""
    width, _, px = readme_hero.pixels(path)
    alpha = px[3::4]
    found, left = [], readme_hero.TEXT_X * readme_hero.SCALE - 16
    for line in readme_hero.LINES:
        size = line[3] * readme_hero.SCALE
        rows = range(line[0] * readme_hero.SCALE - size, line[0] * readme_hero.SCALE + size // 4)
        start = next(x for x in range(left, width) if inked(alpha, width, rows, x))
        end = next(x for x in range(start, width) if not inked(alpha, width, rows, x))
        full = [y for y in rows if any(alpha[y * width + x] == 255 for x in range(start, end))]
        found.append(full[-1] + 1)
    return found


class PictureTest(unittest.TestCase):
    def test_the_readme_opens_with_the_picture(self):
        # no heading above it: the hero names Vitruvian, and its alt text does for a reader that shows no image
        self.assertTrue(readme().startswith(PICTURE + "\n"))

    def test_the_hero_stands_where_the_figure_alone_stood(self):
        text = readme()
        self.assertNotIn("preview.png", text)
        self.assertNotRegex(text, r"(?m)^# ")
        self.assertLess(text.index("docs/readme/hero-light.png"), text.index("docs/readme/demo.gif"))

    def test_the_marketplace_keeps_its_preview(self):
        self.assertTrue(os.path.isfile(os.path.join(helpers.REPO, "preview.png")))


class FilesTest(unittest.TestCase):
    def test_each_is_twice_its_size_transparent_and_bare(self):
        for scheme in readme_hero.INKS:
            with self.subTest(scheme=scheme):
                path = shipped(scheme)
                with open(path, "rb") as f:
                    parts = list(readme_hero.chunks(f.read()))
                self.assertEqual({kind for kind, _, _ in parts}, {b"IHDR", b"IDAT", b"IEND"})
                header = parts[0][1]
                self.assertEqual((int.from_bytes(header[:4]), int.from_bytes(header[4:8])), SIZE)
                # 8 bits a channel, RGBA: the page shows through
                self.assertEqual(tuple(header[8:10]), (8, 6))
                self.assertLess(os.path.getsize(path), MAX_BYTES)
                # shown at 840 px: drawn at least twice that, so it stays sharp on any screen
                self.assertGreaterEqual(SIZE[0], 2 * 840)

    def test_every_opaque_pixel_is_an_ink_of_its_scheme(self):
        x0, y0, size = (v * readme_hero.SCALE for v in readme_hero.FIGURE)
        for scheme, ink in readme_hero.INKS.items():
            with self.subTest(scheme=scheme):
                width, height, px = readme_hero.pixels(shipped(scheme))
                self.assertEqual(px[3], 0, "the corner is transparent")
                figure, words = set(), set()
                for i, alpha in enumerate(px[3::4]):
                    if alpha != 255:
                        continue
                    x, y = i % width, i // width
                    inside = x0 <= x < x0 + size and y0 <= y < y0 + size
                    (figure if inside else words).add("#" + px[4 * i : 4 * i + 3].hex())
                self.assertEqual(figure, {ink["figure"]})
                self.assertEqual(words, {ink[line[5]] for line in readme_hero.LINES})

    def test_each_line_stands_on_the_scripts_baseline(self):
        want = [line[0] * readme_hero.SCALE for line in readme_hero.LINES]
        for scheme in readme_hero.INKS:
            with self.subTest(scheme=scheme):
                self.assertEqual(baselines(shipped(scheme)), want)


@unittest.skipUnless(test_export_pdf.BROWSER, "needs Chromium or Chrome")
class ScriptTest(unittest.TestCase):
    """The script draws in whatever face stands in for Inter here: the figure and every baseline still match. Another
    browser may smooth the figure's edges its own way, so the figure is held to its place, not to its every pixel."""

    def test_it_draws_the_figure_in_its_place_and_each_line_on_its_baseline(self):
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as work:
            for scheme in readme_hero.INKS:
                with self.subTest(scheme=scheme):
                    drawn = os.path.join(work, f"hero-{scheme}.png")
                    env = test_export_pdf.browser_env()
                    readme_hero.render(scheme, drawn, browser=test_export_pdf.BROWSER, env=env)
                    with open(drawn, "rb") as f:
                        kinds = {kind for kind, _, _ in readme_hero.chunks(f.read())}
                    self.assertEqual(kinds, {b"IHDR", b"IDAT", b"IEND"})
                    for got, want in zip(figure_box(drawn), figure_box(shipped(scheme)), strict=True):
                        self.assertLessEqual(abs(got - want), 1)
                    self.assertEqual(baselines(drawn), baselines(shipped(scheme)))

    def test_it_refuses_to_draw_the_words_in_another_face(self):
        missing = readme_hero.missing_families()
        if not missing:
            self.skipTest("Inter is installed here")
        with self.assertRaises(SystemExit) as stop:
            readme_hero.main([os.environ["VITRUVIAN_HOME"]])
        self.assertIn("not installed", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
