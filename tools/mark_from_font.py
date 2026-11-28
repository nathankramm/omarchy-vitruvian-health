#!/usr/bin/env python3
"""The app's glyph as an SVG path, read from an installed Nerd Font (D188). Not shipped: it made
pdf_type.MARK, and running it again shows the constant still matches the font.

    python3 -B tools/mark_from_font.py [FONT.ttf] [CODEPOINT]

Prints the font's sha256, the glyph's box in font units and its path, y pointing down, with the box's
top left at 0,0. Reads the TrueType tables with the standard library alone: cmap format 12, head, loca
and a simple glyf outline, whose quadratic curves become SVG Q commands.
"""

import hashlib
import struct
import sys

FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"
# md-human, nf-md-human: the glyph the bar and the window's header show (D76, D78)
HUMAN = 0xF02E6
ON_CURVE = 0x01


def tables(data):
    count = struct.unpack(">H", data[4:6])[0]
    out = {}
    for n in range(count):
        tag, _, offset, length = struct.unpack(">4sIII", data[12 + 16 * n : 28 + 16 * n])
        out[tag.decode("latin-1")] = data[offset : offset + length]
    return out


def glyph_id(cmap, codepoint):
    """The glyph for a code point above U+FFFF, from the cmap's format 12 subtable."""
    count = struct.unpack(">H", cmap[2:4])[0]
    for n in range(count):
        _, _, offset = struct.unpack(">HHI", cmap[4 + 8 * n : 12 + 8 * n])
        if struct.unpack(">H", cmap[offset : offset + 2])[0] != 12:
            continue
        groups = struct.unpack(">I", cmap[offset + 12 : offset + 16])[0]
        for g in range(groups):
            start, end, first = struct.unpack(">III", cmap[offset + 16 + 12 * g : offset + 28 + 12 * g])
            if start <= codepoint <= end:
                return first + codepoint - start
    raise SystemExit(f"no glyph for U+{codepoint:X}")


def glyph_data(t, gid):
    long_loca = struct.unpack(">h", t["head"][50:52])[0] == 1
    if long_loca:
        start, end = struct.unpack(">II", t["loca"][4 * gid : 4 * gid + 8])
    else:
        start, end = (2 * v for v in struct.unpack(">HH", t["loca"][2 * gid : 2 * gid + 4]))
    return t["glyf"][start:end]


def coordinates(data, at, flags, short_bit, same_bit):
    out, value = [], 0
    for f in flags:
        if f & short_bit:
            delta = data[at]
            at += 1
            value += delta if f & same_bit else -delta
        elif not f & same_bit:
            value += struct.unpack(">h", data[at : at + 2])[0]
            at += 2
        out.append(value)
    return out, at


def outline(glyph):
    """(box, contours): each contour a list of (x, y, on_curve)."""
    contours, *box = struct.unpack(">hhhhh", glyph[:10])
    if contours < 0:
        raise SystemExit("a composite glyph: not handled")
    ends = struct.unpack(f">{contours}H", glyph[10 : 10 + 2 * contours])
    at = 10 + 2 * contours
    at += 2 + struct.unpack(">H", glyph[at : at + 2])[0]
    flags = []
    while len(flags) < ends[-1] + 1:
        f = glyph[at]
        at += 1
        flags.append(f)
        if f & 0x08:
            flags += [f] * glyph[at]
            at += 1
    xs, at = coordinates(glyph, at, flags, 0x02, 0x10)
    ys, _ = coordinates(glyph, at, flags, 0x04, 0x20)
    points = [(x, y, bool(f & ON_CURVE)) for x, y, f in zip(xs, ys, flags, strict=True)]
    out, start = [], 0
    for end in ends:
        out.append(points[start : end + 1])
        start = end + 1
    return box, out


def path(box, contours):
    """SVG path data, y down, the box's top left at 0,0. Two off-curve points in a row imply the
    on-curve point halfway between them."""
    x_min, _, _, y_max = box

    def at(x, y):
        return f"{x - x_min:g},{y_max - y:g}"

    out = []
    for contour in contours:
        n = len(contour)
        first = next(i for i, p in enumerate(contour) if p[2])
        ring = contour[first:] + contour[:first] + [contour[first]]
        out.append(f"M{at(*ring[0][:2])}")
        pending = None
        for x, y, on in ring[1:]:
            if on and pending is None:
                out.append(f"L{at(x, y)}")
            elif on:
                out.append(f"Q{at(*pending)} {at(x, y)}")
                pending = None
            elif pending is None:
                pending = (x, y)
            else:
                mid = ((pending[0] + x) / 2, (pending[1] + y) / 2)
                out.append(f"Q{at(*pending)} {at(*mid)}")
                pending = (x, y)
        if n:
            out.append("Z")
    return "".join(out)


def main(argv):
    font = argv[0] if argv else FONT
    codepoint = int(argv[1], 16) if len(argv) > 1 else HUMAN
    with open(font, "rb") as f:
        data = f.read()
    t = tables(data)
    box, contours = outline(glyph_data(t, glyph_id(t["cmap"], codepoint)))
    print(f"font_sha256={hashlib.sha256(data).hexdigest()}")
    print(f"units_per_em={struct.unpack('>H', t['head'][18:20])[0]}")
    print(f"box={box[2] - box[0]} {box[3] - box[1]}")
    print(f"path={path(box, contours)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
