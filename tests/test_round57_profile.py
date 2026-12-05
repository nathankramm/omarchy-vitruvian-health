"""Round 57, R54-3: Your setup's readings no test failed on when they were gone. A side said of one part never goes to
another, a condition in the experience note is read as Limits are, a move is known by every name it goes by, a saint's
name is no street, and two numbers to three places are a place, comma or not. Every value is synthetic."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import profile


class SideTest(unittest.TestCase):
    def test_a_side_said_of_one_part_is_not_anothers(self):
        """Round 33, G-6: with two parts named, a side elsewhere in the line is the other part's."""
        sides = {p["body_part"]: p["side"] for p in profile.limit_parts("Bad right knee. Lower back gets tight")}
        self.assertEqual(sides, {"knee": "right", "lower_back": ""})


class NoteTest(unittest.TestCase):
    def test_a_condition_in_the_experience_note_is_read(self):
        """Round 42, A3: an operation or an injury in the note is held to as Limits are, or named for the person."""
        for said in ("Fused L4-L5", "Herniated disc in 2021", "Sprained ankle last spring", "Fractured wrist as a kid"):
            with self.subTest(said=said):
                prof = {"experience": {"level": "3+", "note": f"Lifting for ten years. {said}. Enjoys rowing."}}
                self.assertIn(said, profile.limits_text(prof))
                self.assertNotIn("Enjoys rowing", profile.limits_text(prof))


class MoveNamesTest(unittest.TestCase):
    def test_a_name_goes_overhead_by_any_of_its_words(self):
        """Round 30, H4: a shoulder press and a pull-up go overhead, whatever the name says of it."""
        for name in ("Seated dumbbell shoulder press", "Strict pull-ups", "Dead hang"):
            with self.subTest(name=name):
                self.assertEqual(profile.moves_in(name, ["overhead"]), ["overhead"])
        self.assertEqual(profile.moves_in("Goblet squat", ["overhead"]), [])


class ScrubTest(unittest.TestCase):
    def test_a_saints_name_keeps_the_number_before_it(self):
        """Round 42, M7: "St." before a saint's name is a clinic's, never a street's end, with or without a cap word."""
        for text in ("Knee rehab, 12 St. Mary's sessions left", "Max 45 St. Luke's rehab said"):
            with self.subTest(text=text):
                self.assertEqual(profile.scrub(text, profile.HEALTH_STREET), text)

    def test_a_street_still_goes(self):
        self.assertEqual(profile.scrub("Physio at 12 Oak St", profile.HEALTH_STREET), "Physio at")

    def test_coordinates_go_with_no_comma(self):
        """Round 35, E-8: two numbers to three places or more are a place, whatever lies between them."""
        for text in ("Clinic at 52.5200 13.4050 on Mondays", "Bad knee; physio at 48.8566 2.3522"):
            with self.subTest(text=text):
                kept = profile.scrub(text, profile.HEALTH_STREET)
                self.assertNotIn("52.5200", kept)
                self.assertNotIn("48.8566", kept)
                self.assertNotIn("2.3522", kept)


if __name__ == "__main__":
    unittest.main()
