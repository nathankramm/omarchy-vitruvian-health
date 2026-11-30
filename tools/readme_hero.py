#!/usr/bin/env python3
"""The README's hero, light and dark (D463): the figure of assets/vitruvian-large.png in each scheme's ink, the name
and its lines in Inter Display and Inter, on a transparent 1600 x 560 page drawn at twice its size. Not shipped.

    python3 -B tools/readme_hero.py OUT              # hero-dark.png and hero-light.png in OUT; needs Inter installed
    python3 -B tools/readme_hero.py --any-font OUT   # the same in whatever face stands in for Inter: the layout only
    python3 -B tools/readme_hero.py --check          # draws both and compares each with docs/readme's, pixel by pixel
    python3 -B tools/readme_hero.py --strip IN OUT   # IN's pixels byte for byte, with no chunk but IHDR, IDAT and IEND

The owner approved a drawing of this design on 2026-11-29; docs/readme holds that drawing with its metadata dropped
(--strip). This script draws it again: the figure exactly, and every line at the approved drawing's baseline, so with
Inter and Inter Display installed --check says whether the words match too.
"""

import base64
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))

from vitruvian import verbs_export  # noqa: E402

FIGURE_PNG = os.path.join(ROOT, "assets", "vitruvian-large.png")
SHIPPED = os.path.join(ROOT, "docs", "readme", "hero-{}.png")
WIDTH, HEIGHT, SCALE = 1600, 560, 2
# 500 px square, 40 px in from the left and centered top to bottom; the words start 64 px past it
FIGURE = (40, (HEIGHT - 500) // 2, 500)
TEXT_X = 40 + 500 + 64
INKS = {
    "dark": {"figure": "#a9b1d6", "title": "#c0caf5", "first": "#9aa5ce", "bold": "#c0caf5", "last": "#7aa2f7"},
    "light": {"figure": "#4c5374", "title": "#1f2335", "first": "#4c5374", "bold": "#1f2335", "last": "#2e7de9"},
}
# (baseline, family, weight, size, letter-spacing, ink, words). Each baseline is where the approved drawing has it:
# its column centered beside the figure, the last line 34 px under the bold line's box. A baseline set in SVG holds
# in any face, so a stand-in face moves no line up or down.
LINES = (
    (221, "Inter Display", 600, 140, -2, "title", "Vitruvian"),
    (307, "Inter", 400, 44, 0, "first", "Da Vinci drew the ideal man in 1490."),
    (366, "Inter", 600, 44, 0, "bold", "Vitruvian measures you against yours."),
    (448, "Inter", 400, 34, 0, "last", "An Omarchy plugin  ·  free and open source"),
)
FAMILIES = ("Inter", "Inter Display")
BROWSER_FLAGS = (
    *verbs_export.BROWSER_FLAGS,
    "--hide-scrollbars",
    f"--force-device-scale-factor={SCALE}",
    f"--window-size={WIDTH},{HEIGHT}",
    "--default-background-color=00000000",
)
KEPT_CHUNKS = (b"IHDR", b"IDAT", b"IEND")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def page(scheme):
    """The hero as one page: an SVG the size of the image, the figure a mask of the large figure's alpha."""
    ink = INKS[scheme]
    with open(FIGURE_PNG, "rb") as f:
        figure = base64.b64encode(f.read()).decode("ascii")
    x, y, size = FIGURE
    words = "".join(
        f'<text x="{TEXT_X}" y="{baseline}" fill="{ink[key]}" style="font: {weight} {px}px &quot;{family}&quot;,'
        f' sans-serif; letter-spacing: {spacing}px; white-space: pre">{text}</text>'
        for baseline, family, weight, px, spacing, key, text in LINES
    )
    return (
        '<!doctype html><html><head><meta charset="utf-8"><style>html, body { margin: 0; overflow: hidden;'
        f" width: {WIDTH}px; height: {HEIGHT}px; background: transparent }}</style></head><body>"
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" style="display: block">'
        f'<mask id="figure" style="mask-type: alpha"><image href="data:image/png;base64,{figure}"'
        f' x="{x}" y="{y}" width="{size}" height="{size}"/></mask>'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{ink["figure"]}" mask="url(#figure)"/>'
        f"{words}</svg></body></html>"
    )


def missing_families():
    """The faces of FAMILIES fontconfig would not give the browser: it names a stand-in for each."""
    if not shutil.which("fc-match"):
        return list(FAMILIES)
    missing = []
    for family in FAMILIES:
        found = subprocess.run(["fc-match", "-f", "%{family}", family], capture_output=True, text=True).stdout
        if family not in found.split(","):
            missing.append(family)
    return missing


def chunks(data):
    """(type, body, the chunk's bytes whole) of each chunk of a PNG."""
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG")
    i = 8
    while i < len(data):
        (n,) = struct.unpack(">I", data[i : i + 4])
        yield data[i + 4 : i + 8], data[i + 8 : i + 8 + n], data[i : i + 12 + n]
        i += 12 + n


def stripped(data):
    """The PNG with no chunk but its header, its pixels and its end, each byte for byte."""
    return PNG_SIGNATURE + b"".join(whole for kind, _, whole in chunks(data) if kind in KEPT_CHUNKS)


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def recompressed(data):
    """The same filtered rows, deflated as tightly as zlib can, in one IDAT: smaller, the pixels unchanged."""
    parts = list(chunks(data))
    header = next(body for kind, body, _ in parts if kind == b"IHDR")
    rows = zlib.decompress(b"".join(body for kind, body, _ in parts if kind == b"IDAT"))
    body = chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
    return PNG_SIGNATURE + body


def _unfilter(kind, row, prev, bpp):
    if kind == 0:
        return row
    if kind == 2:
        return bytearray((a + b) & 255 for a, b in zip(row, prev, strict=True))
    for x in range(len(row)):
        left = row[x - bpp] if x >= bpp else 0
        if kind == 1:
            row[x] = (row[x] + left) & 255
        elif kind == 3:
            row[x] = (row[x] + ((left + prev[x]) >> 1)) & 255
        else:
            up, corner = prev[x], (prev[x - bpp] if x >= bpp else 0)
            pa, pb, pc = abs(up - corner), abs(left - corner), abs(left + up - 2 * corner)
            near = left if pa <= pb and pa <= pc else (up if pb <= pc else corner)
            row[x] = (row[x] + near) & 255
    return row


def pixels(path):
    """(width, height, RGBA bytes) of an 8-bit RGBA PNG, as the browser writes one and as the hero is."""
    with open(path, "rb") as f:
        parts = list(chunks(f.read()))
    header = next(body for kind, body, _ in parts if kind == b"IHDR")
    width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", header)
    if (depth, color, interlace) != (8, 6, 0):
        raise ValueError(f"{path}: not 8-bit RGBA without interlace")
    raw = zlib.decompress(b"".join(body for kind, body, _ in parts if kind == b"IDAT"))
    stride = width * 4
    out, prev = bytearray(), bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        prev = _unfilter(raw[start], bytearray(raw[start + 1 : start + 1 + stride]), prev, 4)
        out += prev
    return width, height, bytes(out)


def scratch():
    """A folder for the browser: in TMPDIR when Chromium's socket path fits under it (D451), else in /tmp."""
    own = tempfile.gettempdir()
    base = own if verbs_export.socket_fits(os.path.join(own, "vh-")) else "/tmp"
    return tempfile.mkdtemp(prefix="vh-", dir=base)


def render(scheme, out, browser=None, env=None):
    """Draws one hero into `out` with no metadata; the browser's own exit when it drew nothing."""
    found = browser or verbs_export.browser(dict(os.environ))
    if not found:
        sys.exit("readme_hero: needs Chromium or Chrome")
    work = scratch()
    try:
        path = os.path.join(work, "hero.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(page(scheme))
        shot = os.path.join(work, "hero.png")
        argv = [found, *BROWSER_FLAGS, f"--user-data-dir={work}/profile", f"--screenshot={shot}", "file://" + path]
        run_env = {**(env or os.environ), "TMPDIR": work}
        done = subprocess.run(argv, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=run_env)
        if not os.path.isfile(shot):
            sys.exit(f"readme_hero: the browser exited {done.returncode} and drew nothing: {done.stderr[-400:]}")
        with open(shot, "rb") as f:
            data = recompressed(stripped(f.read()))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    with open(out, "wb") as f:
        f.write(data)


def compare(drawn, shipped):
    """{"figure": n, "words": n}: the pixels that differ in the figure's square and outside it, and the largest
    difference of any channel."""
    w1, h1, a = pixels(drawn)
    w2, h2, b = pixels(shipped)
    if (w1, h1) != (w2, h2):
        raise ValueError(f"{drawn} is {w1} x {h1}, {shipped} is {w2} x {h2}")
    x0, y0, size = (v * SCALE for v in FIGURE)
    counts, largest = {"figure": 0, "words": 0}, 0
    for i in range(0, len(a), 4):
        if a[i : i + 4] == b[i : i + 4]:
            continue
        x, y = (i // 4) % w1, (i // 4) // w1
        counts["figure" if x0 <= x < x0 + size and y0 <= y < y0 + size else "words"] += 1
        largest = max(largest, *(abs(a[i + k] - b[i + k]) for k in range(4)))
    return {**counts, "largest": largest}


def main(argv):
    any_font = "--any-font" in argv
    args = [a for a in argv if a != "--any-font"]
    if args[:1] == ["--strip"] and len(args) == 3:
        with open(args[1], "rb") as f:
            data = stripped(f.read())
        with open(args[2], "wb") as f:
            f.write(data)
        return 0
    if len(args) != 1:
        sys.exit(__doc__.split("\n\n")[1])
    missing = missing_families()
    if missing and not any_font:
        sys.exit(f"readme_hero: {' and '.join(missing)} not installed; --any-font draws the layout in a stand-in face")
    if args[0] != "--check":
        for scheme in INKS:
            render(scheme, os.path.join(args[0], f"hero-{scheme}.png"))
        return 0
    differ = False
    with tempfile.TemporaryDirectory(prefix="vh-") as work:
        for scheme in INKS:
            drawn = os.path.join(work, f"hero-{scheme}.png")
            render(scheme, drawn)
            found = compare(drawn, SHIPPED.format(scheme))
            differ = differ or found["figure"] or found["words"]
            print(f"{scheme}: {found['figure']} pixels differ in the figure, {found['words']} elsewhere", end="")
            print(f" (at most {found['largest']} in a channel)" if found["largest"] else "")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
