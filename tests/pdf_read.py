"""A printed PDF read back for the tests (D188): its words with their boxes, from pdftotext, and a page's
pixels, from pdftoppm, both in points from the page's top left."""

import functools
import html
import os
import re
import subprocess
import tempfile

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
PAGE = re.compile(r"<page [^>]*>(.*?)</page>", re.S)
WHITE = 250


class Word:
    def __init__(self, page, x0, y0, x1, y1, text):
        self.page, self.x0, self.y0, self.x1, self.y1, self.text = page, x0, y0, x1, y1, text

    def __repr__(self):
        return f"Word({self.page}, {self.text!r}, x {self.x0:.1f}-{self.x1:.1f}, y {self.y0:.1f}-{self.y1:.1f})"


def words(pdf):
    """Every word on every page, in reading order."""
    with tempfile.NamedTemporaryFile(suffix=".html", dir=os.environ["VITRUVIAN_HOME"]) as out:
        subprocess.run(["pdftotext", "-bbox", pdf, out.name], check=True, capture_output=True)
        text = out.read().decode("utf-8")
    found = []
    for n, body in enumerate(PAGE.findall(text), 1):
        for x0, y0, x1, y1, word in WORD.findall(body):
            found.append(Word(n, float(x0), float(y0), float(x1), float(y1), html.unescape(word)))
    return found


class Box:
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1

    @property
    def height(self):
        return self.y1 - self.y0

    @property
    def middle(self):
        return (self.y0 + self.y1) / 2

    def __repr__(self):
        return f"Box(x {self.x0:.2f}-{self.x1:.2f}, y {self.y0:.2f}-{self.y1:.2f})"


@functools.lru_cache(maxsize=2)
def _raster(pdf, mtime, page, scale):
    """One page as PPM bytes; its file is gone before this returns. The last two are kept, since a test reads one
    page many times."""
    with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as folder:
        stem = os.path.join(folder, "p")
        argv = ["pdftoppm", "-r", str(72 * scale), "-f", str(page), "-l", str(page), "-singlefile", pdf, stem]
        subprocess.run(argv, check=True, capture_output=True)
        with open(stem + ".ppm", "rb") as f:
            return f.read()


class Raster:
    """One page's pixels at `scale` px per point."""

    def __init__(self, pdf, page=1, scale=8):
        # at 8 px a point one tall page is over 100 MB, and the look tests raster a page per word they check: each
        # page is rendered once and its file deleted at once (round 28: they once left 3.1 GB behind)
        data = _raster(pdf, os.path.getmtime(pdf), page, scale)
        magic, width, height, _, self.pixels = data.split(maxsplit=4)
        assert magic == b"P6", magic
        self.width, self.height, self.scale = int(width), int(height), scale

    def rgb(self, x, y):
        at = 3 * (y * self.width + x)
        return tuple(self.pixels[at : at + 3])

    def _span(self, x0, y0, x1, y1):
        s = self.scale
        return range(max(0, int(x0 * s)), min(self.width, int(x1 * s))), range(
            max(0, int(y0 * s)), min(self.height, int(y1 * s))
        )

    def inked(self, x0, y0, x1, y1):
        """The pixels in this box that aren't white, as (x, y, rgb) in pixels."""
        xs, ys = self._span(x0, y0, x1, y1)
        return [(x, y, c) for y in ys for x in xs if min(c := self.rgb(x, y)) < WHITE]

    def ink_box(self, x0, y0, x1, y1, dark=128):
        """The box, in points, of the dark pixels in this box; None when there are none."""
        hits = [(x, y) for x, y, c in self.inked(x0, y0, x1, y1) if sum(c) / 3 < dark]
        if not hits:
            return None
        s = self.scale
        return Box(
            min(x for x, _ in hits) / s,
            min(y for _, y in hits) / s,
            (max(x for x, _ in hits) + 1) / s,
            (max(y for _, y in hits) + 1) / s,
        )


class Line:
    def __init__(self, first):
        self.page, self.words = first.page, [first]

    @property
    def text(self):
        return " ".join(w.text for w in self.words)

    @property
    def x0(self):
        return self.words[0].x0

    @property
    def y0(self):
        return min(w.y0 for w in self.words)

    @property
    def y1(self):
        return max(w.y1 for w in self.words)

    def __repr__(self):
        return f"Line({self.page}, {self.text!r}, x {self.x0:.1f}, y {self.y0:.1f}-{self.y1:.1f})"


def _middle(word):
    return (word.y0 + word.y1) / 2


def lines(pdf):
    """Every line on every page, top to bottom, its words left to right: each word whose middle is inside the
    line so far. Words of two sizes on one baseline have boxes of two heights. By place, not pdftotext's
    order, which reads a right-aligned dose apart from its name (D195)."""
    out = []
    for w in sorted(words(pdf), key=lambda w: (w.page, _middle(w), w.x0)):
        if out and out[-1].page == w.page and out[-1].y0 <= _middle(w) <= out[-1].y1:
            out[-1].words.append(w)
        else:
            out.append(Line(w))
    for line in out:
        line.words.sort(key=lambda w: w.x0)
    return out


class Rule:
    """A horizontal line across the column: its rows, its ink in points of solid line, and its color."""

    def __init__(self, page, top, bottom, thickness, color):
        self.page, self.top, self.bottom, self.thickness, self.color = page, top, bottom, thickness, color

    def __repr__(self):
        return f"Rule({self.page}, y {self.top:.2f}-{self.bottom:.2f}, {self.thickness:.2f} pt, {self.color})"


def rules(pdf, pages, x0, x1, scale=8):
    """Every horizontal line that runs the column from x0 to x1, page by page. A row is part of one when
    nearly all its pixels are inked; text never is, for the gaps between its letters."""
    found = []
    for n in range(1, pages + 1):
        page = Raster(pdf, n, scale)
        xs = range(int(x0 * scale), int(x1 * scale))
        run = []
        for y in range(page.height):
            row = [page.rgb(x, y) for x in xs]
            if sum(min(c) < WHITE for c in row) >= 0.97 * len(row):
                run.append((y, row))
                continue
            if run:
                found.append(_rule(n, run, scale))
                run = []
    return found


def _rule(page, run, scale):
    darkest = min((min(c) for _, row in run for c in row))
    # each row's ink: how far from white its pixels are, against the line's own darkest
    ink = sum(sum(255 - min(c) for c in row) / len(row) / (255 - darkest) for _, row in run)
    middle = min(run, key=lambda r: sum(min(c) for c in r[1]))[1]
    color = tuple(round(sum(c[k] for c in middle) / len(middle)) for k in range(3))
    return Rule(page, run[0][0] / scale, (run[-1][0] + 1) / scale, ink / scale, color)
