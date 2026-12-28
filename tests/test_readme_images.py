"""The README shows the window from the sample (round 23): Body, Health, Plan and Records, and the plan PDF on a phone,
each crisp at the size GitHub shows it, with no metadata, and each reviewed by its sha256 before it ships (D203). The
HeavySet steps (round 80e) are an iPhone's own screens with that sample's plan, its Timed Exercise switch (round 80i)
three more with a test's farmer carry. Its demo (round 46) is a GIF at the top: 8 to 12 seconds, under 4 MB, looping,
with no block but its frames' own, and it shows today's window (round 80g). The hero above it (round 53) shows no data:
tests/test_readme_hero.py holds it."""

import bisect
import itertools
import os
import re
import shutil
import struct
import subprocess
import sys
import unittest
import zlib

import helpers

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import readme_hero  # noqa: E402

WINDOWS = ("body", "health", "plan", "records", "liftosaur", "heavyset", "heavyset-shortcut")
SHOTS = (*WINDOWS, "plan-pdf-phone", "heavyset-steps", "heavyset-timed")
DEMO = "docs/readme/demo.gif"
HERO = ("docs/readme/hero-dark.png", "docs/readme/hero-light.png")
IMG = re.compile(r'<img src="([^"]+)" width="(\d+)" alt="([^"]+)">')


def readme():
    with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
        return f.read()


def png_size_and_chunks(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    width, height = struct.unpack(">II", data[16:24])
    chunks, i = set(), 8
    while i < len(data):
        (n,) = struct.unpack(">I", data[i : i + 4])
        chunks.add(data[i + 4 : i + 8].decode("ascii"))
        i += 12 + n
    return width, height, chunks


def top_right(path, wide=540, tall=120):
    """The pixels of a picture's top right corner, as rows of RGB."""
    with open(path, "rb") as f:
        parts = list(readme_hero.chunks(f.read()))
    header = next(body for kind, body, _ in parts if kind == b"IHDR")
    width, _, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", header)
    assert (depth, color, interlace) == (8, 2, 0), path
    raw = zlib.decompress(b"".join(body for kind, body, _ in parts if kind == b"IDAT"))
    stride = width * 3
    rows, prev = [], bytearray(stride)
    for y in range(tall):
        start = y * (stride + 1)
        prev = readme_hero._unfilter(raw[start], bytearray(raw[start + 1 : start + 1 + stride]), prev, 3)
        rows.append(bytes(prev[-wide * 3 :]))
    return rows


def gif_facts(path):
    """(width, height, seconds one loop plays, {extension: count}) of a GIF, read block by block."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:6] == b"GIF89a", path
    width, height = struct.unpack("<HH", data[6:10])
    i = 13 + (3 * 2 ** ((data[10] & 7) + 1) if data[10] & 0x80 else 0)
    hundredths, blocks = 0, {}
    while data[i] != 0x3B:
        if data[i] == 0x21:
            label, j = data[i + 1], i + 2
            name = data[j + 1 : j + 1 + data[j]].decode("ascii", "replace") if label == 0xFF else f"{label:#x}"
            blocks[name] = blocks.get(name, 0) + 1
            if label == 0xF9:
                hundredths += struct.unpack("<H", data[j + 2 : j + 4])[0]
        else:
            assert data[i] == 0x2C, (path, i)
            flags, j = data[i + 9], i + 10
            j += (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0) + 1
        while data[j] != 0:
            j += data[j] + 1
        i = j + 1
    return width, height, hundredths / 100, blocks


def magick(*args):
    return subprocess.run(["magick", *args], capture_output=True, check=True, timeout=120).stdout


def demo_row(seconds, y):
    """The x of each button's side the demo shows on row y, this many seconds in: a side is one bright pixel wide."""
    path = os.path.join(helpers.REPO, DEMO)
    delays = [int(d) for d in magick("identify", "-format", "%T\n", path).split()]
    frame = bisect.bisect_right(list(itertools.accumulate(delays)), seconds * 100)
    row = magick(
        *(f"{path}[0-{frame}]", "-coalesce", "-delete", "0--2", "-crop", f"1240x1+20+{y}"),
        *("+repage", "-alpha", "off", "-depth", "8", "rgb:-"),
    )
    pixels = [row[i : i + 3] for i in range(0, len(row), 3)]
    ground = max(set(pixels), key=pixels.count)
    bright = [sum(abs(a - b) for a, b in zip(pixel, ground, strict=True)) > 60 for pixel in pixels] + [False]
    return [20 + x for x in range(1, 1240) if bright[x] and not bright[x - 1] and not bright[x + 1]]


class ReadmeImagesTest(unittest.TestCase):
    def test_each_view_and_the_phone_are_shown(self):
        shown = {src: int(width) for src, width, _ in IMG.findall(readme())}
        for name in SHOTS:
            with self.subTest(name=name):
                self.assertIn(f"docs/readme/{name}.png", shown)

    def test_each_reads_at_its_size_and_carries_no_metadata(self):
        for src, width, alt in IMG.findall(readme()):
            if not src.startswith("docs/readme/") or not src.endswith(".png") or src in HERO:
                continue
            with self.subTest(src=src):
                w, _, chunks = png_size_and_chunks(os.path.join(helpers.REPO, src))
                # drawn at twice the size it is shown, so text stays sharp on any screen
                self.assertGreaterEqual(w, 2 * int(width))
                self.assertLessEqual(int(width), 840)
                self.assertEqual(chunks, {"IHDR", "IDAT", "IEND"})
                self.assertIn("sample", alt)

    def test_every_window_shows_the_same_header(self):
        """Every view has one header, Add a document and Ask your agent at its right. Round 80c: Body and Records were
        still pictures from before Ask your agent."""
        corners = {name: top_right(os.path.join(helpers.REPO, f"docs/readme/{name}.png")) for name in WINDOWS}
        for name in WINDOWS:
            with self.subTest(name=name):
                self.assertTrue(corners[name] == corners["plan"], "its header is not the Plan picture's")

    def test_the_demo_opens_the_readme(self):
        text = readme()
        shown = {src: (int(width), alt) for src, width, alt in IMG.findall(text)}
        self.assertIn(DEMO, shown)
        self.assertLess(text.index(DEMO), text.index("## What it does"))
        self.assertIn("sample", shown[DEMO][1])
        self.assertLessEqual(shown[DEMO][0], 840)

    def test_the_demo_plays_8_to_12_seconds_under_4_mb(self):
        path = os.path.join(helpers.REPO, DEMO)
        width, _, seconds, blocks = gif_facts(path)
        self.assertGreaterEqual(width, 1280)
        self.assertLess(os.path.getsize(path), 4 * 1024 * 1024)
        self.assertGreaterEqual(seconds, 8)
        self.assertLessEqual(seconds, 12)
        # it loops, and holds nothing but its frames' timing: no comment, no XMP, no other application's block
        self.assertEqual(blocks.get("NETSCAPE2.0"), 1)
        self.assertEqual(set(blocks), {"NETSCAPE2.0", "0xf9"})

    @unittest.skipUnless(shutil.which("magick"), "ImageMagick isn't installed here")
    def test_the_demo_shows_todays_window(self):
        """Round 80g: it was from before Ask your agent and Export to workout app. The Plan tab, eight seconds in: the
        header's four tabs, then Add a document and Ask your agent; below it, after Make a plan's filled button, Save
        plan as PDF, Export to workout app and Edit setup. Each button is two sides."""
        header = demo_row(8, 76)
        self.assertEqual(len([x for x in header if x < 900]), 2 * 4, header)
        self.assertEqual(len([x for x in header if x > 900]), 2 * 2, header)
        actions = [x for x in demo_row(8, 128) if x < 760]
        self.assertEqual(len(actions), 2 * 3, actions)

    @unittest.skipUnless(helpers.DEV_REPO, "the sweep is a dev-only file")
    def test_each_is_reviewed_by_its_sha256(self):
        import hashlib

        with open(os.path.join(helpers.REPO, "tools", "release-sweep.txt"), encoding="utf-8") as f:
            reviewed = {tuple(line.split("\t")[1:3]) for line in f if line.startswith("binary\t")}
        for path in [f"docs/readme/{name}.png" for name in SHOTS] + [DEMO, *HERO]:
            with self.subTest(path=path):
                self.assertTrue(os.path.exists(os.path.join(helpers.REPO, path)), "no such picture")
                with open(os.path.join(helpers.REPO, path), "rb") as f:
                    self.assertIn((hashlib.sha256(f.read()).hexdigest(), path), reviewed)


if __name__ == "__main__":
    unittest.main()
