"""A read that can be wrong in ways no check sees waits for the person (round 63): a photo, a scan (a PDF with no text
to read) and anything the local model reads. In round 62, OCR of a photographed lab report dropped decimal points
("04" for 0.4, "52" for 5.2), and Vitruvian saved such a value on its own. Standard library only: a PDF's text is
found in its own streams."""

import re
import zlib

PHOTO, SCAN, LOCAL = "photo", "scan", "local"
PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif")
# Review's top line: what was read, and what to do
LINES = {
    PHOTO: "Read from a photo: check each value against your paper, then confirm.",
    SCAN: "Read from a scan: check each value against your paper, then confirm.",
    LOCAL: "Read by the local model: check each value against your paper, then confirm.",
}
# the agent Omarchy runs on this computer (agent.DISPLAY_NAMES: "Local model")
LOCAL_AGENT = "local"
# a PDF is read this far for its text, and a stream unpacked this far: a scan's pages are images, and no text runs this
# long before its first word
MOST_BYTES = 64 * 1024 * 1024
MOST_UNPACKED = 8 * 1024 * 1024
# a stream's dictionary and its start: "<< … >> stream", never the "stream" that ends one ("endstream")
STREAM = re.compile(rb"(?<!end)stream\r?\n")
# streams that are never a page's text: an image, a font, a color profile, the file's own tables, its metadata
NOT_TEXT = re.compile(rb"/Image\b|/FontFile|/Length1\b|/Type\s*/(?:XRef|ObjStm|Metadata)\b|/N\s+[134]\b")
# a text object that shows its text: "BT … (LDL) Tj … ET", or a TJ array; "3 Tr" is text drawn invisibly, as a scanner
# lays its own reading over the image, and is no text to read
TEXT_SHOWN = re.compile(rb"\bBT\s(?:(?!\bET\b).)*?(?:\)\s*Tj|\]\s*TJ|>\s*Tj|\)\s*'|\)\s*\")", re.S)
INVISIBLE = re.compile(rb"\b3\s+Tr\b")


def of(paths, agent):
    """The risk of this read: PHOTO, SCAN, LOCAL or "". A document's own form comes first, as the person sees it."""
    for path in paths:
        low = path.lower()
        if low.endswith(PHOTO_TYPES):
            return PHOTO
        if low.endswith(".pdf") and not has_text(path):
            return SCAN
    return LOCAL if agent == LOCAL_AGENT else ""


def line(risk):
    return LINES.get(risk, "")


def has_text(path):
    """A PDF shows text a reader can take as written. One that can't be read, or is encrypted, has none it can trust."""
    try:
        with open(path, "rb") as f:
            data = f.read(MOST_BYTES)
    except OSError:
        return False
    if b"/Encrypt" in data:
        return False
    return any(_shows_text(content) for content in _streams(data))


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


def _shows_text(content):
    if INVISIBLE.search(content) and not re.search(rb"\b[0-2]\s+Tr\b", content):
        return False
    return bool(TEXT_SHOWN.search(content))
