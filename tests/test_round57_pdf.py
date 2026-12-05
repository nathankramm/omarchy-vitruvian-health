"""Round 57, R54-3: the record PDF's page rules no test failed on when they were gone. A short table moves to the next
page whole, and Daily sits beside Fitness only where every piece of both fits its half. Every value is synthetic."""

import unittest

import test_record_pdf
from test_record_pdf_units import bp_home
from vitruvian import export


def short_table(doc):
    """A section drawn as rows, short enough to move whole."""
    return next(
        s for s in doc["summary"] + doc["history"] if not s["inline"] and 2 <= len(s["rows"]) <= export.PAIR_MOST_ROWS
    )


class ShortTableTest(unittest.TestCase):
    def test_a_short_table_moves_to_the_next_page_whole(self):
        """With room left for its heading and one row, a short table starts the next page, never splits there."""
        s = short_table(test_record_pdf.doc_of(test_record_pdf.owners_shape()))
        book = export._Pages()
        book.pages[-1].append({"title": "a section above it"})
        book.left = export._fixed_pt(s) + export._row_pt(s, s["rows"][0], export.WIDTH_PT) + 0.5
        book.place(s)
        placed = [p for page in book.pages for p in page if p["title"].startswith(s["title"])]
        self.assertEqual(len(book.pages), 2, [[p["title"] for p in page] for page in book.pages])
        self.assertEqual([(p["rows"], p["continued"]) for p in placed], [(s["rows"], False)])


class PairTest(unittest.TestCase):
    def sides(self, home):
        doc = test_record_pdf.doc_of(home)
        return [p for p in export._pairs(doc["summary"] + doc["history"]) if isinstance(p, tuple)]

    def test_too_wide_for_a_half_each_takes_the_page(self):
        """At 158/101 a blood pressure's pieces don't fit Daily's half: Daily and Fitness each take the full width."""
        self.assertEqual(self.sides(bp_home(158, 101)), [])

    def test_where_every_piece_fits_they_sit_side_by_side(self):
        self.assertEqual([(a["title"], b["title"]) for a, b in self.sides(bp_home(126, 79))], [("Daily", "Fitness")])


if __name__ == "__main__":
    unittest.main()
