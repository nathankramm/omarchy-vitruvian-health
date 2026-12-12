"""A synthetic one-page PDF with a text layer, for the tests and the sample's downloads (round 65): Helvetica's own
codes, or a Type0 font whose codes only its ToUnicode map reads, as a browser's print writes them; or a page that is
one image, as a scan is. Never a real document."""

import zlib


def document(lines, cmap=False):
    """A page showing these lines, one under another."""
    if cmap:
        codes = {c: 3 + i for i, c in enumerate(sorted({c for line in lines for c in line}))}
        content = _shown(lines, lambda line: _type0_line(line, codes))
        font = (
            b"<< /Type /Font /Subtype /Type0 /BaseFont /AAAAAA+Synthetic /Encoding /Identity-H "
            b"/DescendantFonts [6 0 R] /ToUnicode 7 0 R >>"
        )
        cid = (
            b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /AAAAAA+Synthetic "
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /DW 500 >>"
        )
        return _pdf([_page_objects(content), font, cid, _stream(_to_unicode(codes))])
    content = _shown(lines, lambda line: b"(" + _escaped(line) + b") Tj")
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    return _pdf([_page_objects(content), font])


def scan():
    """A page that is one gray image and shows no text, as a scanner writes it."""
    content = zlib.compress(b"q 612 0 0 792 0 0 cm /Im1 Do Q")
    image = (
        b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray /BitsPerComponent 8 "
        b"/Length 4 >>\nstream\n\x80\x80\x80\x80\nendstream"
    )
    page = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /Im1 5 0 R >> >> "
    page += b"/Contents 4 0 R >>"
    return _pdf([(page, _stream(content, flate=True)), image])


def _shown(lines, show):
    body = b"BT /F1 11 Tf 14 TL 72 720 Td " + b" T* ".join(show(line) for line in lines) + b" ET"
    return zlib.compress(body)


def _type0_line(line, codes):
    """A line as a TJ array, a word to a hex string, the gap between words wide, as Skia writes a line."""
    words = [b"<" + "".join(f"{codes[c]:04X}" for c in word).encode() + b">" for word in line.split(" ")]
    return b"[" + b" -250 ".join(words) + b"] TJ"


def _escaped(text):
    raw = text.encode("latin-1")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _to_unicode(codes):
    """A ToUnicode map: the first half of the codes as pairs, the rest as one range each, so both are read."""
    items = sorted(codes.items(), key=lambda kv: kv[1])
    half = len(items) // 2
    pairs = b"".join(f"<{code:04X}> <{ord(c):04X}>\n".encode() for c, code in items[:half])
    ranges = b"".join(f"<{code:04X}> <{code:04X}> <{ord(c):04X}>\n".encode() for c, code in items[half:])
    return (
        b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Adobe-Identity-UCS def\n"
        b"1 begincodespacerange <0000> <FFFF> endcodespacerange\n"
        + f"{half} beginbfchar\n".encode()
        + pairs
        + b"endbfchar\n"
        + f"{len(items) - half} beginbfrange\n".encode()
        + ranges
        + b"endbfrange\nendcmap CMapName currentdict /CMap defineresource pop end end"
    )


def _page_objects(content):
    page = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> "
    page += b"/Contents 4 0 R >>"
    return page, _stream(content, flate=True)


def _stream(body, flate=False):
    head = b"<< /Length %d" % len(body) + (b" /Filter /FlateDecode" if flate else b"") + b" >>"
    return head + b"\nstream\n" + body + b"\nendstream"


def _pdf(objects):
    """Objects 3 and 4 are the page and its content, 5 on as given; 1 and 2 the catalog and the page tree."""
    (page, content), *rest = objects
    bodies = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", page, content, *rest]
    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(bodies, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(bodies) + 1)
    out += b"".join(b"%010d 00000 n \n" % at for at in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(bodies) + 1, xref)
    return bytes(out)
