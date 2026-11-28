"""The scrub and the README agree (round 25, review #17): the address and ID forms the review found saved word for word
are left out where a pattern can tell them reliably, and the README says exactly which forms. "400 Broadway" (a number
and one word) is no reliable form: it stays, and the README doesn't promise it."""

import unittest

import helpers
from vitruvian import profile


class TheReviewsFormsTest(unittest.TestCase):
    def test_each_is_left_out(self):
        for typed, gone in (
            ("Train near 221B Baker Street", "221B"),
            ("Mail: PO Box 4521", "4521"),
            ("Gym at Hauptstraße 12", "Hauptstraße 12"),
            ("Near LS1 6AB", "LS1 6AB"),
            ("SSN 123 45 6789 on file", "6789"),
            ("member ID ABC-123-456-789", "ABC-123-456-789"),
        ):
            with self.subTest(typed=typed):
                self.assertNotIn(gone, profile.scrub(typed, profile.HEALTH_STREET))

    def test_health_text_stays(self):
        for typed in (
            "Left shoulder hurts pressing overhead",
            "max 20 lb per Dr Lee",
            "BP 128 82 this morning",
            "Two surgeries on the left knee, 2019 and 2021",
            "Vitamin B12 500 mcg",
        ):
            with self.subTest(typed=typed):
                self.assertEqual(profile.scrub(typed, profile.HEALTH_STREET), typed)

    def test_a_number_and_one_word_stays(self):
        self.assertEqual(profile.scrub("400 Broadway", profile.HEALTH_STREET), "400 Broadway")


class TheReadmeTest(unittest.TestCase):
    def test_it_names_the_forms_and_no_more(self):

        with open(f"{helpers.REPO}/README.md", encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertNotIn("An address or an ID number typed into Your setup is left out", text)
        self.assertIn("Other forms can get through, so don't type them.", text)


if __name__ == "__main__":
    unittest.main()


class Round28FormsTest(unittest.TestCase):
    """Round 28, review #17: the forms the second review found kept, where a pattern can tell them reliably."""

    def test_each_is_left_out(self):
        for typed, gone in (
            ("Kaiser12345678", "12345678"),
            ("12345678A", "12345678"),
            ("ID_12345678", "12345678"),
            ("SSN on file: 123 45 6789", "6789"),
            ("Call +44 20 7946 0958 first", "7946"),
            ("Berliner Straße 12", "Straße 12"),
            ("Lives at 12 Abbey Close", "Abbey Close"),
        ):
            with self.subTest(typed=typed):
                self.assertNotIn(gone, profile.scrub(typed, profile.HEALTH_STREET))

    def test_a_gyms_place_line_too(self):
        self.assertNotIn("Abbey Close", profile.scrub("PureGym, 12 Abbey Close, Leeds"))

    def test_plain_numbers_and_words_stay(self):
        for typed in (
            "3 sets close to failure",
            "Add 5 lb, +2 reps when it feels easy",
            "Bench 185 for 5, squat 225 for 3",
            "Walk 8000 steps",
            "Rest 90 s between sets",
        ):
            with self.subTest(typed=typed):
                self.assertEqual(profile.scrub(typed, profile.HEALTH_STREET), typed)

    def test_the_readme_names_what_stays(self):
        with open(f"{helpers.REPO}/README.md", encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertIn("even inside a word", text)
        self.assertIn('"Via Roma 10"', text)
