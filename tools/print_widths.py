#!/usr/bin/env python3
"""The print face's widths, measured by the browser that prints (D459). Not shipped: it writes
python/vitruvian/face_widths.py, and running it again shows that module still matches the bundled faces.

    python3 -B tools/print_widths.py [--check]

Lays each character of CHARACTERS, and each pair of them, out at 1000 px in each of a record cell's looks,
in the page's own faces (loaded from their bytes, as pdf_pages.MEASURE does) and with no system font, as a print has.
Writes each character's advance and each pair's kerning that widens it, in thousandths of an em, rounded up; a pair
that narrows is left out, so a text's width reckoned from them is never less than the print's. --check writes
nothing and exits 1 when the module differs from what the faces measure now.
"""

import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))

from vitruvian import pdf_pages, pdf_type, verbs_export  # noqa: E402

MODULE = os.path.join(ROOT, "python", "vitruvian", "face_widths.py")
# a record cell's three looks: a label's proportional figures, the tabular figures of a date or an ideal, and a
# value's, or an old date's, in the semibold (export.CSS)
STYLES = {"label": (400, "normal"), "regular": (400, "tabular-nums"), "bold": (600, "tabular-nums")}
# the faces load from their bytes, then every span's width goes in the body's data-widths
REPORT = 'document.body.setAttribute("data-height", document.body.getBoundingClientRect().height);'
WIDTHS = (
    "var out = {}; document.querySelectorAll('span').forEach(function (s) {"
    " out[s.id] = s.getBoundingClientRect().width; });"
    " document.body.setAttribute('data-widths', JSON.stringify(out));"
)
# a layout unit is a 64th of a pixel: less than this is the measure's own grain, not kerning
GRAIN = 0.1
# what the engine's own values, dates and ideals print beside printable ASCII (a no-break space first)
BESIDE = "–—−·≤≥₂µμ′″’…×°²±"
CHARACTERS = "".join(map(chr, range(0x20, 0x7F))) + "\u00a0" + BESIDE


def page(texts):
    spans = []
    for i, text in enumerate(texts):
        for look, (weight, numeric) in STYLES.items():
            style = f"font-size: 1000px; font-weight: {weight}; font-variant-numeric: {numeric}; white-space: pre"
            spans.append(f'<div><span id="c{i}-{look}" style="{style}">{html.escape(text)}</span></div>')
    script = pdf_pages.MEASURE.replace(REPORT, WIDTHS)
    assert script != pdf_pages.MEASURE, "pdf_pages.MEASURE no longer reports the body's height"
    head = f'<!doctype html><html><head><meta charset="utf-8"><style>{pdf_type.base_css()}</style></head>'
    return f"{head}<body>{''.join(spans)}{script}</body></html>"


def measure(texts):
    """{look: (each text's width in thousandths of an em, kerned as the print kerns it)}."""
    found = verbs_export.browser(dict(os.environ))
    if not found:
        sys.exit("print_widths: needs Chromium or Chrome")
    work = tempfile.mkdtemp(prefix="vw-", dir="/tmp")
    try:
        fonts = os.path.join(work, "fonts.conf")
        with open(fonts, "w", encoding="utf-8") as f:
            f.write(verbs_export.NO_SYSTEM_FONTS)
        path = os.path.join(work, "widths.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(page(texts))
        argv = [found, *verbs_export.BROWSER_FLAGS, f"--user-data-dir={work}/profile", "--dump-dom", "file://" + path]
        env = {**os.environ, "FONTCONFIG_FILE": fonts, "TMPDIR": work}
        dom = subprocess.run(argv, capture_output=True, text=True, timeout=300, env=env).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    got = re.search(r'data-widths="([^"]*)"', dom)
    if not got:
        sys.exit("print_widths: the browser left no widths (a face did not load)")
    widths = json.loads(html.unescape(got.group(1)))
    return {look: tuple(widths[f"c{i}-{look}"] for i in range(len(texts))) for look in STYLES}


def tables():
    """({look: each character's advance}, {look: {(a, b): what the pair adds}}), rounded up."""
    chars = list(CHARACTERS)
    pairs = [a + b for a in chars for b in chars]
    single, both = measure(chars), measure(pairs)
    advance = {look: tuple(math.ceil(round(w, 3)) for w in single[look]) for look in STYLES}
    kern = {}
    for look in STYLES:
        at = dict(zip(chars, single[look], strict=True))
        adds = {p: both[look][n] - at[p[0]] - at[p[1]] for n, p in enumerate(pairs)}
        kern[look] = {(p[0], p[1]): math.ceil(k) for p, k in adds.items() if k > GRAIN}
    return advance, kern


def module(advance, kern):
    """face_widths.py's text."""
    out = [
        "\"\"\"The print face's widths (D459): each character's advance and each pair's kerning that widens it, in",
        "thousandths of an em, rounded up, in a record cell's three looks, as the browser that prints lays the bundled",
        "faces out. Made by tools/print_widths.py: never edit it, run the tool again after the faces change.",
        '"""',
        "",
        "# printable ASCII and what the engine's own values, dates and ideals print beside it",
        f'MEASURED = "".join(map(chr, range(0x20, 0x7F))) + "\\u00a0{BESIDE}"',
        "",
        "",
        "def _numbers(text):",
        "    return tuple(int(n) for n in text.split())",
        "",
        "",
        "def _pairs(text):",
        '    """{(a, b): n} from "a b n" triples of code points."""',
        "    found = _numbers(text)",
        "    return {(chr(found[i]), chr(found[i + 1])): found[i + 2] for i in range(0, len(found), 3)}",
        "",
        "",
        "ADVANCE = {",
    ]
    for look, widths in advance.items():
        out += [f'    "{look}": _numbers(', '        """']
        out += ["        " + " ".join(map(str, widths[n : n + 16])) for n in range(0, len(widths), 16)]
        out += ['        """', "    ),"]
    out += ["}", "KERN = {"]
    for look, pairs in kern.items():
        triples = [f"{ord(a)} {ord(b)} {k}" for (a, b), k in sorted(pairs.items())]
        out += [f'    "{look}": _pairs(', '        """']
        out += ["        " + "  ".join(triples[n : n + 8]) for n in range(0, len(triples), 8)]
        out += ['        """', "    ),"]
    out += ["}", ""]
    return "\n".join(out)


def main(argv):
    text = module(*tables())
    if argv == ["--check"]:
        with open(MODULE, encoding="utf-8") as f:
            same = f.read() == text
        print("face_widths.py matches the faces" if same else "face_widths.py differs from the faces: run the tool")
        return 0 if same else 1
    with open(MODULE, "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
