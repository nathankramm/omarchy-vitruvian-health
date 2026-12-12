"""Round 57, R54-3: the brief's rules no test failed on when they were gone. A man under a waist priority whose fat to
lose reads "none" is given his energy range, never a cut (D184). (Its height test went with the plan's fingerprint in
round 65: a new height flags a plan only through what it moves, tests/test_plan_flags.py.) Every value is synthetic."""

import unittest

import helpers
import test_coach


class NoFatToLoseTest(unittest.TestCase):
    def test_a_waist_priority_with_no_fat_to_lose_is_given_the_energy_range(self):
        """170 cm, 100 kg at 13.51% measured: a waist far over its ideal, so the waist leads, and a few grams over his
        13.5%, so the weight is over its ideal (no hold) while the fat to lose rounds to "none"."""
        home = helpers.new_home()
        helpers.write_index(
            home,
            [
                helpers.entry("height", 170, "2026-10-01", unit="cm"),
                helpers.entry("weight", 100, "2026-10-20", unit="kg"),
                helpers.entry("waist", 100, "2026-10-20", unit="cm"),
                helpers.entry("body_fat_pct", 13.51, "2026-10-20", source="checkin", unit="%"),
            ],
        )
        b = test_coach.save_profile(home)
        self.assertEqual((b["priority"], b["hold"], b["gaps"]["fat_to_lose"]), ("waist", "", "none"))
        intake, energy = b["nutrition"]["intake_kcal_per_day"], b["nutrition"]["energy_kcal_per_day"]
        self.assertEqual((intake["low"], intake["high"]), (energy["low"], energy["high"]))
        self.assertEqual(intake["basis"], "your daily energy estimate")


if __name__ == "__main__":
    unittest.main()
