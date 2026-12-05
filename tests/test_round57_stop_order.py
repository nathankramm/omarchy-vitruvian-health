"""Round 57, item 19: the blood-pressure stop's order of readings, which no test failed on when it was gone. A
document's reading has a day and no time, so it counts at the end of its own day, never before every timed reading
and never at the start of its day. Every reading is synthetic."""

import datetime as dt
import unittest

from helpers import entry
from test_bp_stop_holds import TODAY, bp, card, home_with, stop_ids

STOP_WORDS = "Seek medical care now."


def doc(n, s, d):
    """A reading from a document: its day, n days ago, and no time."""
    day = (TODAY - dt.timedelta(days=n)).isoformat()
    return [
        entry("bp_systolic", s, day, "document", unit="mmHg"),
        entry("bp_diastolic", d, day, "document", unit="mmHg"),
    ]


class DocumentOrderTest(unittest.TestCase):
    def test_a_week_of_a_documents_readings_after_a_timed_high_lifts_it(self):
        """A cuff's 185/122, then a visit's readings on three days over a week: the readings since it make the
        average, as a cuff's would. Read before every timed reading, they were never "since"."""
        home = home_with(bp(20, 185, 122), doc(10, 138, 88), doc(6, 136, 86), doc(3, 134, 84))
        self.assertEqual(stop_ids(home), [])
        self.assertNotIn(STOP_WORDS, " ".join(card(home)["health"]["notes"]))

    def test_the_same_days_document_is_the_reading_named(self):
        """A cuff's 190/125 that morning and a document's 185/122 dated that day: the document's counts last, so the
        stop names it."""
        home = home_with(bp(8, 190, 125, hour=7), doc(8, 185, 122))
        said = " ".join(card(home)["health"]["notes"])
        self.assertIn(f"Blood pressure 185/122 mmHg on Oct 22. {STOP_WORDS}", said)


if __name__ == "__main__":
    unittest.main()
