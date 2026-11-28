"""The PDF look tests keep their temp files small and remove them (round 28; round 25 found test_plan_pdf_look leaving
3.1 GB of page rasters in /tmp): a raster comes on pdftoppm's stdout, never as a file, and one page read twice is
rendered once."""

import os
import shutil
import unittest

import helpers
import pdf_read

# one Letter-wide page with a black box, written by hand: the smallest PDF pdftoppm reads
CONTENT = b"0 0 0 rg 72 72 144 144 re f"


def tiny_pdf(folder):
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 306 396] /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(CONTENT) + CONTENT + b"\nendstream",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    path = os.path.join(folder, "tiny.pdf")
    with open(path, "wb") as f:
        f.write(out)
    return path


def files_under(folder):
    return sorted(os.path.join(d, n) for d, _, names in os.walk(folder) for n in names)


@unittest.skipUnless(shutil.which("pdftoppm"), "needs poppler")
class RasterTidyTest(unittest.TestCase):
    def test_a_raster_leaves_nothing_behind(self):
        # the guard's own temp root, made by helpers
        folder = os.path.dirname(helpers.new_home())
        pdf = tiny_pdf(folder)
        before = files_under(os.environ["VITRUVIAN_HOME"])
        page = pdf_read.Raster(pdf, 1, scale=2)
        self.assertEqual(page.rgb(2 * 100, 2 * (396 - 100)), (0, 0, 0))
        self.assertEqual(files_under(os.environ["VITRUVIAN_HOME"]), before)

    def test_one_page_read_twice_is_rendered_once(self):
        pdf = tiny_pdf(os.path.dirname(helpers.new_home()))
        pdf_read._raster.cache_clear()
        pdf_read.Raster(pdf, 1, scale=2)
        pdf_read.Raster(pdf, 1, scale=2)
        self.assertEqual(pdf_read._raster.cache_info().misses, 1)


if __name__ == "__main__":
    unittest.main()
