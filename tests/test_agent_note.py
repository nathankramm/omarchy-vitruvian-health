"""The agent's note on a document is shown as Review shows it (round 33, D1-12 and D2-9). A document can steer what
the agent writes about it: a 2,569-character note ("URGENT: your doctor asks you to call 555-0100 …") passed the check
and came back whole in the "Added n values" banner, phone number and all, where Review cut it at 200 characters. Both
now take the ID, phone and address forms out and cut the note at a word near 200 characters. Every value is
synthetic."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import intake

LONG = "URGENT: your doctor asks you to call 555-010-0199 today about these results. " * 30


class NoteTest(unittest.TestCase):
    def test_a_long_note_is_cut_at_a_word(self):
        shown = intake.shown_note(LONG)
        self.assertLessEqual(len(shown), intake.NOTE_CHARS)
        self.assertTrue(shown.endswith("…"), shown)
        self.assertIn(shown[:-1].rsplit(" ", 1)[1], LONG.split())

    def test_a_phone_number_is_taken_out(self):
        self.assertNotIn("555", intake.shown_note(LONG))
        self.assertNotIn("555", intake.shown_note("Call 555-010-0199."))

    def test_a_short_note_stays_whole(self):
        self.assertEqual(intake.shown_note("Two values were unreadable."), "Two values were unreadable.")
        self.assertEqual(intake.shown_note(None), "")


if __name__ == "__main__":
    unittest.main()
