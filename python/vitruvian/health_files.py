"""Which files in Downloads are health files, for Add a document's list (round 65, D512): an export Vitruvian reads
itself, a PDF whose own text reads as a health report, and a picture whose name says health (round 72); never one of
Vitruvian's own (round 73). Everything else waits behind "Show all files". Standard library only: a PDF's text is read
here, from its own streams, and goes nowhere."""

import datetime as dt
import functools
import os
import re
import unicodedata
import zlib

from . import apple_health, dictionary, health_auto_export, health_connect, whoop

PHOTOS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
# a scan with no text is taken to be added for two weeks: an older one is any scan
PHOTO_DAYS = 14
# a picture is a health file by its name alone (round 72, the owner's list: ordinary photos and screenshots among the
# health files): a photo of a paper lab report is welcome, so a name that says so lists it, however old. Each a whole
# word of the name, or with an "s". Never "export" or "records": an export is a zip, known by what it holds, and a
# picture so named is one of a screen ("records-export.png", round 74, the owner's live screenshots)
HINT_WORDS = frozenset(
    {
        "lab",
        "laboratory",
        "result",
        "report",
        "scan",
        "blood",
        "bloodwork",
        "panel",
        "cbc",
        "lipid",
        "a1c",
        "hba1c",
        "cholesterol",
        "glucose",
        "visit",
        "doctor",
        "clinic",
        "medical",
        "checkup",
        "health",
        "whoop",
        "dexa",
        "dxa",
        "inbody",
    }
)
# Vitruvian's own files are never health files, whatever they hold (round 73, the owner's Add list): Save PDF's and Copy
# for your agent's "Vitruvian 2026-11-03.pdf" and ".html" (verbs_export.free_name, export.TITLE), Save plan as PDF's
# "Vitruvian plan 2026-11-03.pdf" (plan_export.TITLE), Back up's "Vitruvian backup 2026-11-16.zip" and the one made
# before a restore (backup.free_name, backup.TITLE and BEFORE), each " 2", " 3", … the same day; and any name starting
# "vitruvian-": the PDFs and screenshots Vitruvian's tools leave
OWN_TITLES = ("Vitruvian", "Vitruvian plan", "Vitruvian backup", "Vitruvian backup before restore")
OWN_NAME = re.compile("(?:" + "|".join(map(re.escape, OWN_TITLES)) + r") \d{4}-\d{2}-\d{2}(?: \d+)?\.(?:pdf|html|zip)")
OWN_PREFIX = "vitruvian-"
# where a name's words part: a capital after a small letter ("LabResults")
CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
# the exports Vitruvian reads itself (verbs_add.EXPORTS), recognized by what they hold
EXPORTS = (
    (apple_health, health_connect, whoop, health_auto_export)
    if health_connect.ENABLED
    else (apple_health, whoop, health_auto_export)
)
# a PDF is read this far for its text, and a stream unpacked this far: a lab report is far smaller, and a larger PDF
# waits behind Show all unread
MOST_BYTES = 16 * 1024 * 1024
MOST_UNPACKED = 4 * 1024 * 1024
# a stream's dictionary and its start: "<< … >> stream", never the "stream" that ends one ("endstream")
STREAM = re.compile(rb"(?<!end)stream\r?\n")
# streams that are never a page's text: an image, a font's own program, a color profile, the file's own tables
NOT_TEXT = re.compile(rb"/Image\b|/FontFile|/Length1\b|/Type\s*/(?:XRef|ObjStm|Metadata)\b|/N\s+[134]\b")
# a token of a page's text: a literal string (one level of nested parentheses), a hex string, an array's ends, a
# number, an operator
TOKEN = re.compile(
    rb"\((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*\)|<[0-9A-Fa-f\s]*>|\[|\]|[-+]?(?:\d+\.?\d*|\.\d+)|[A-Za-z'\"*]+",
    re.S,
)
# what shows a string, and what moves to a new place on the page (a new place reads as a space)
SHOWS = (b"Tj", b"'", b'"')
MOVES = (b"Td", b"TD", b"T*", b"Tm", b"BT", b"ET")
# a gap in a TJ array this wide (thousandths of a text space) is a space between words
WORD_GAP = 180
ESCAPES = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
# a ToUnicode map's pairs and ranges
BFCHAR = re.compile(rb"beginbfchar(.*?)endbfchar", re.S)
BFRANGE = re.compile(rb"beginbfrange(.*?)endbfrange", re.S)
HEX = re.compile(rb"<([0-9A-Fa-f\s]*)>")
RANGE_ROW = re.compile(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f\s]*>|\[[^\]]*\])")

# a download still running: Firefox's, Chromium's, Safari's
PARTIAL = (".part", ".crdownload", ".download")
# what a health report says and a payslip or a benefits summary doesn't (D512): a value in a lab unit, from the
# dictionary's labs (a bare "%" is any document's); a lab's own range; a body scan's name
RANGE_WORDS = ("reference range", "reference interval", "ref range", "standard range")
SCAN_WORDS = ("dxa", "dexa")
# a lab's name as a report prints it, from the dictionary's labs: those this short, or this common, are any text's
COMMON_NAMES = {"alt", "chol", "trig", "trigs", "lpa", "fpg", "tc", "tg", "hb"}


def is_health(path, name, today):
    """A health file: a known export, a PDF that reads as a health report or has no text (a scan), a picture whose name
    says health."""
    low = name.lower()
    if vitruvians_own(name):
        return False
    if low.endswith(".zip"):
        return export_zip(path)
    if low.endswith(".csv"):
        return name in whoop.OWN_FILES or whoop.is_own(path)
    # Health Auto Export's JSON, by the name Quick Export gives it (round 78) or by its own first bytes (round 77)
    if low.endswith(".json"):
        return health_auto_export.named_as_export(name) or health_auto_export.is_export(path)
    if low.endswith(PHOTOS):
        return named_health(name)
    if low.endswith(".pdf"):
        return pdf_is_health(path, today)
    return False


def named_health(name):
    """A name that says health: "LabResults.png", "blood_panel.jpeg", "HbA1c.webp"; never "IMG_1234.jpg", "Screenshot
    2026-10-29.png" or "labrador.jpg"."""
    stem = os.path.splitext(name)[0]
    words = re.findall(r"[a-z0-9]+", CAMEL.sub(" ", stem).lower())
    return any(w in HINT_WORDS or (w.endswith("s") and w[:-1] in HINT_WORDS) for w in words)


def pdf_is_health(path, today):
    """Its own text reads as a health report; a scan, with no text to read, is taken to be added for two weeks."""
    found = pdf_signals(path)
    if found is None:
        return recent(path, today)
    return reads_as_report(found)


def vitruvians_own(name):
    """A file Vitruvian or its tools wrote: "Vitruvian 2026-11-03.pdf", "Vitruvian backup 2026-11-16 2.zip",
    "vitruvian-plan.pdf"; never "Vitruvian notes.pdf" or "lab-vitruvian.pdf"."""
    return name.lower().startswith(OWN_PREFIX) or OWN_NAME.fullmatch(name) is not None


def needs_read(name):
    """Whether telling a health file from another reads its content: a PDF's text, a zip's names, a CSV's or a JSON
    file's first bytes."""
    return name.lower().endswith((".pdf", ".zip", ".csv", ".json")) and not vitruvians_own(name)


def export_zip(path):
    return any(reader.is_export(path) for reader in EXPORTS) or whoop.looks_like(path)


def recent(path, today):
    try:
        day = dt.date.fromtimestamp(os.path.getmtime(path))
    except OSError:
        return False
    return day >= today - dt.timedelta(days=PHOTO_DAYS)


def reads_as_report(found):
    """A value in a lab unit, a lab's range or a body scan's name, and one more signal of any kind."""
    strong = {s for s in found if not s.startswith("name:")}
    return bool(strong) and len(found) >= 2


def pdf_signals(path):
    """The health-report signals in a PDF's own text: a set, empty where its text has none; None where it shows no
    text at all (a scan). An encrypted PDF, one too large or one that can't be read gives an empty set."""
    try:
        if os.path.getsize(path) > MOST_BYTES:
            return set()
        with open(path, "rb") as f:
            data = f.read(MOST_BYTES)
    except OSError:
        return set()
    if not data.startswith(b"%PDF") or b"/Encrypt" in data:
        return set()
    streams = list(_streams(data))
    maps = [m for m in (_to_unicode(s) for s in streams) if m[0] or m[1]]
    pieces = [p for s in streams if b"BT" in s for p in _pieces(s)]
    if not any(p for p in pieces if p.strip()):
        return None
    found = set()
    for text in _readings(pieces, maps):
        found |= signals(text)
    return found


def signals(text):
    """The signals in a text: "unit:mg/dl" for a value in a lab unit, "range", "scan", "name:ldl" for a lab's name."""
    spaced = " ".join(unicodedata.normalize("NFKC", text).lower().split())
    found = {"unit:" + m.group(1) for m in _units().finditer(spaced)}
    # a word a page shows in pieces ("Refer" "ence") is read whole with the spaces left out
    squeezed = spaced.replace(" ", "")
    if any(w.replace(" ", "") in squeezed for w in RANGE_WORDS):
        found.add("range")
    if any(re.search(rf"(?<![a-z0-9]){w}(?![a-z0-9])", spaced) for w in SCAN_WORDS):
        found.add("scan")
    found |= {"name:" + m.group(1) for m in _names().finditer(spaced)}
    return found


@functools.cache
def _units():
    units = {
        unicodedata.normalize("NFKC", u).lower().replace(" ", "")
        for m in dictionary.by_id().values()
        if m["group"] == "labs"
        for u in m.get("accept_units", {})
        if u != "%"
    }
    alternatives = "|".join(re.escape(u) for u in sorted(units, key=len, reverse=True))
    return re.compile(rf"\d ?({alternatives})(?![a-z])")


@functools.cache
def _names():
    names = {
        a.lower()
        for m in dictionary.by_id().values()
        if m["group"] == "labs"
        for a in (m["label"], *m.get("aliases", ()))
        if len(a) > 2 and a.lower() not in COMMON_NAMES
    }
    alternatives = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(rf"(?<![a-z0-9])({alternatives})(?![a-z0-9])")


def _streams(data):
    """Each stream's content, unpacked where it is Flate, but for those that are never text."""
    at = 0
    while True:
        found = STREAM.search(data, at)
        if found is None:
            return
        end = data.find(b"endstream", found.end())
        if end < 0:
            return
        at = end + len(b"endstream")
        head = data[max(0, data.rfind(b"obj", 0, found.start())) : found.start()]
        if NOT_TEXT.search(head):
            continue
        body = data[found.end() : end]
        if b"/FlateDecode" in head:
            body = _unpacked(body)
        elif b"/Filter" in head:
            continue
        if body:
            yield body


def _unpacked(body):
    try:
        return zlib.decompressobj().decompress(body, MOST_UNPACKED)
    except zlib.error:
        return b""


def _pieces(content):
    """A content stream's shown strings in order, as raw codes, with b" " where the text moves or a word gap falls."""
    out, operands, in_array = [], [], None
    for token in TOKEN.findall(content):
        if token == b"[":
            in_array = []
        elif token == b"]" and in_array is not None:
            operands.append(in_array)
            in_array = None
        elif token[:1] in b"(<":
            (in_array if in_array is not None else operands).append(_string(token))
        elif token[:1] in b"+-.0123456789":
            if in_array is not None and float(token) < -WORD_GAP:
                in_array.append(b" ")
            elif in_array is None:
                operands.append(None)
        else:
            out.extend(_shown(token, operands))
            operands = []
    return out


def _shown(operator, operands):
    if operator in SHOWS:
        return [*(o for o in operands if isinstance(o, bytes)), b" "]
    if operator == b"TJ":
        return [*(p for o in operands if isinstance(o, list) for p in o), b" "]
    if operator in MOVES:
        return [b" "]
    return []


def _string(token):
    if token[:1] == b"<":
        digits = re.sub(rb"\s", b"", token[1:-1])
        return bytes.fromhex((digits + b"0" * (len(digits) % 2)).decode())
    body, out, i = token[1:-1], bytearray(), 0
    while i < len(body):
        c = body[i : i + 1]
        if c != b"\\":
            out += c
            i += 1
            continue
        nxt = body[i + 1 : i + 2]
        octal = re.match(rb"[0-7]{1,3}", body[i + 1 : i + 4])
        if octal:
            out.append(int(octal.group(), 8) & 0xFF)
            i += 1 + len(octal.group())
        else:
            out += ESCAPES.get(nxt, b"" if nxt in b"\r\n" else nxt)
            i += 2
    return bytes(out)


def _to_unicode(stream):
    """A ToUnicode map: ({code: text}, [(low, high, first text or [texts])]), empty where the stream is none."""
    if b"begincmap" not in stream and b"beginbf" not in stream:
        return {}, []
    pairs = {}
    for block in BFCHAR.findall(stream):
        codes = HEX.findall(block)
        for src, dst in zip(codes[::2], codes[1::2], strict=False):
            pairs[_hex(src)] = _utf16(_hex(dst))
    ranges = []
    for block in BFRANGE.findall(stream):
        for low, high, dst in RANGE_ROW.findall(block):
            targets = [_utf16(_hex(d)) for d in HEX.findall(dst)] if dst[:1] == b"[" else _hex(dst[1:-1])
            ranges.append((_hex(low), _hex(high), targets))
    return pairs, ranges


def _hex(digits):
    digits = re.sub(rb"\s", b"", digits)
    return bytes.fromhex((digits + b"0" * (len(digits) % 2)).decode())


def _utf16(raw):
    return raw.decode("utf-16-be", errors="replace")


def _readings(pieces, maps):
    """The text each way it may be written: as Latin-1 (a simple font), and each string through the ToUnicode map
    that reads the most of it (a string is shown in one font, and each font has its own map)."""
    yield b"".join(pieces).decode("latin-1")
    if maps:
        yield "".join(" " if p == b" " else _best(p, maps) for p in pieces)


def _best(raw, maps):
    return max((_decoded(raw, cmap) for cmap in maps), key=len)


def _decoded(raw, cmap):
    pairs, ranges = cmap
    widths = sorted({len(k) for k in pairs} | {len(r[0]) for r in ranges}, reverse=True) or [1]
    out, i = [], 0
    while i < len(raw):
        for width in widths:
            text = _mapped(raw[i : i + width], pairs, ranges)
            if text is not None:
                out.append(text)
                i += width
                break
        else:
            i += widths[-1]
    return "".join(out)


def _mapped(code, pairs, ranges):
    if code in pairs:
        return pairs[code]
    for low, high, targets in ranges:
        if len(code) == len(low) and low <= code <= high:
            step = int.from_bytes(code, "big") - int.from_bytes(low, "big")
            if isinstance(targets, list):
                return targets[step] if step < len(targets) else None
            first = int.from_bytes(targets, "big") + step
            return _utf16(first.to_bytes(max(2, len(targets)), "big"))
    return None


def is_name_listable(name):
    """A file the lists may name: never a hidden file or a download still running."""
    return not name.startswith(".") and not name.lower().endswith(PARTIAL)
