"""Round 35, C1-12: the postcode scrub read a vertebra and a weight as a UK postcode, so Limits "Herniated L4 5kg max"
was saved as "Herniated max" and "Fused T12 5lb limit" as "Fused limit": the cap was gone and barbell lifts came back.
A postcode's inward part never holds C, I, K, M, O or V (Royal Mail's format), and in health text a number and a unit
("5lb") is a weight; a real postcode is still left out everywhere."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import profile


class SpineWeightTest(unittest.TestCase):
    def test_a_level_and_a_weight_stay_in_limits(self):
        for typed in ("Herniated L4 5kg max", "Fused T12 5lb limit", "C5 6kg cap", "Herniated l4 5kg max"):
            with self.subTest(typed=typed):
                self.assertEqual(profile.scrub(typed, profile.HEALTH_STREET), typed)

    def test_a_postcode_still_goes(self):
        for typed, form in (
            ("Near LS1 6AB", "LS1 6AB"),
            ("near sw1a 1aa", "sw1a 1aa"),
            ("near sw1a1aa", "sw1a1aa"),
            ("Gym at L4 0TH", "L4 0TH"),
        ):
            for street in (profile.STREET, profile.HEALTH_STREET):
                with self.subTest(typed=typed, health=street is profile.HEALTH_STREET):
                    self.assertNotIn(form, profile.scrub(typed, street))

    def test_saved_limits_keep_the_cap(self):
        prof, errors = profile.clean(
            {
                "where": {"kind": "gym", "place": "Kestrel Bay"},
                "equipment": {},
                "days_per_week": 3,
                "minutes_per_session": 45,
                "limits": "Herniated L4 5kg max",
                "experience": {"level": "1-3"},
            }
        )
        self.assertEqual(prof["limits"], "Herniated L4 5kg max", errors)


if __name__ == "__main__":
    unittest.main()
