"""The type system both PDFs share (D185): one bundled typeface in two weights and a fixed print palette,
so a PDF looks the same on every machine, whatever its fonts, theme, DPI or locale. Each face rides in the
page as a data URL: read from the plugin's folder, it needs no file beside the page, on a machine with no
such font or in the browser fallback's copy."""

import base64
import functools
import html
import math
import os
import re

from . import face_widths
from .dictionary import PLUGIN_ROOT

FONT_FOLDER = os.path.join(PLUGIN_ROOT, "assets", "fonts")
FACES = ((400, "AdwaitaSans-Regular.woff2"), (600, "AdwaitaSans-SemiBold.woff2"))
FAMILY = "Vitruvian Print"
# the code points both faces hold, read from their own cmap: tools/font_subset.sh cuts wider ranges than the
# font fills
BUNDLED = (
    (0x0020, 0x007E),
    (0x00A0, 0x00AC),
    (0x00AE, 0x0148),
    (0x014A, 0x017F),
    (0x0192, 0x0192),
    (0x02C6, 0x02DC),
    (0x03BC, 0x03BC),
    (0x2010, 0x2015),
    (0x2018, 0x2022),
    (0x2026, 0x2026),
    (0x2030, 0x2030),
    (0x2032, 0x2033),
    (0x2039, 0x203A),
    (0x2044, 0x2044),
    (0x2070, 0x2071),
    (0x2074, 0x2089),
    (0x20AC, 0x20AC),
    (0x2122, 0x2122),
    (0x2190, 0x2193),
    (0x2212, 0x2212),
    (0x2248, 0x2248),
    (0x2260, 0x2260),
    (0x2264, 0x2265),
)
EM = 1000
# a character the faces' table doesn't measure counts an em and a half, wider than any it does
UNMEASURED = 1500
UNSEEN = "\u2060"
_MEASURED_AT = {c: i for i, c in enumerate(face_widths.MEASURED)}


def width(text, look, size):
    """`text`'s width in points at `size` in a record cell's `look` (D459): its characters' advances and every pair's
    kerning that widens it, never less than the print's; a word joiner has none."""
    shown = text.replace(UNSEEN, "")
    advance, kern = face_widths.ADVANCE[look], face_widths.KERN[look]
    units = sum(advance[_MEASURED_AT[c]] if c in _MEASURED_AT else UNMEASURED for c in shown)
    units += sum(kern.get(pair, 0) for pair in zip(shown, shown[1:], strict=False))
    return units * size / EM


# what a page's text is: the style sheet and the mark hold no words
NOT_TEXT = re.compile(r"<style>.*?</style>|<svg.*?</svg>|<[^>]+>", re.S)
# fixed, never the user's theme: black and grays, and one accent that still reads dark in grayscale
INK = "#141414"
# what must be read; MUTED only for a footer or a column's head, which a person needn't read at the rack
SOFT = "#444444"
MUTED = "#767676"
FAINT = "#d4d4d4"
ACCENT = "#9c3d22"
# the accent's family, light: under a day's band and the doctor lines, 8% of the accent on white (D195)
TINT = "#f7efed"
# the app's glyph, md-human (nf-md-human, U+F02E6) from Material Design Icons by Pictogrammers, Apache 2.0: the
# outline in JetBrainsMono Nerd Font that the bar and the window's header show, read by tools/mark_from_font.py
# (D188). Its box's top left is 0,0 and y points down
MARK_BOX = (750, 832)
MARK_PATH = (
    "M750,291L500,291L500,832L416,832L416,582L334,582L334,832L250,832L250,291L0,291L0,207L750,207L750,291Z"
    "M375,0Q410,0 434.5,24.5Q459,49 459,83Q459,117 434.5,141.5Q410,166 375,166Q340,166 315.5,141.5"
    "Q291,117 291,83Q291,49 315.5,24.5Q340,0 375,0Z"
)
# a CSS pixel in points: the browser snaps a drawing's box to whole pixels
PX = 0.75


@functools.cache
def _face(weight, name):
    with open(os.path.join(FONT_FOLDER, name), "rb") as f:
        data = base64.b64encode(f.read()).decode("ascii")
    return f'@font-face {{ font-family: "{FAMILY}"; font-weight: {weight}; src: url(data:font/woff2;base64,{data}); }}'


def _bundled(character):
    return character.isspace() or any(low <= ord(character) <= high for low, high in BUNDLED)


def holds(page):
    """Whether the bundled faces hold every character of this page's text."""
    return all(_bundled(character) for character in html.unescape(NOT_TEXT.sub(" ", page)))


def mark(color, tall):
    """The glyph as an inline drawing `tall` CSS pixels high. Its box is whole pixels, so the browser doesn't
    round it; the box is a pixel wider than the glyph needs, which sits at its left and its foot."""
    width, height = MARK_BOX
    wide = math.ceil(tall * width / height)
    return (
        f'<svg class="mark" viewBox="0 0 {width} {height}" width="{wide}" height="{tall}" '
        f'preserveAspectRatio="xMinYMax meet" aria-hidden="true"><path d="{MARK_PATH}" fill="{color}"/></svg>'
    )


def rule(side, points, color):
    """A line `points` thick along the top or the bottom of its box, as an empty box's style (D195). The
    browser rounds a border, and a box's height, to whole pixels and a thinner one up to one; a gradient's hard
    stop prints as a shading each viewer samples its own way. A one-pixel box scaled to the width is a solid
    shape of exactly that size, at every zoom."""
    return (
        f'content: ""; position: absolute; {side}: 0; left: 0; right: 0; height: 1px; background: {color}; '
        f"transform: scaleY({points / PX:.4f}); transform-origin: {side};"
    )


def base_css():
    """The faces and what every page starts from. geometricPrecision lays text out from the font alone: left
    to the machine's fontconfig, hinting moves every glyph. Tabular figures go on what lines up and nowhere
    else: in this face they widen a hyphen too, and "push-up" reads "push - up"."""
    faces = "\n".join(_face(weight, name) for weight, name in FACES)
    return f"""{faces}
html {{ background: #fff; color: {INK}; }}
body {{ font-family: "{FAMILY}", sans-serif; font-kerning: normal; text-rendering: geometricPrecision; margin: 0; }}
"""
