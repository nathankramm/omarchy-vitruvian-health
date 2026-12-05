"""Round 57, item 19: the ID scrub's rules no test failed on when they were gone. An SSN after its own label goes in
any mix of spaces and dashes, and an ID after its own word ("ID", "#", "no.", "number") goes whatever word follows it;
a count after a label alone keeps its unit (round 40, M7). Every number is synthetic: 987-65-4320 to 4329 are the
numbers set aside for examples."""

import unittest

import helpers  # noqa: F401  (the engine on the path: the mutant run's copy when it runs this suite)
from vitruvian import identity, profile

SSNS = ("SSN 987 65-4320", "SSN 98765 4321", "social security number 987 65-4322", "Social security no. 98765-4323")
IDS = ("Member ID 48213 days", "Patient ID 4821 years", "Policy number 4822 min", "Account no. 55021 days")


class SsnTest(unittest.TestCase):
    def test_an_ssn_after_its_label_goes_whatever_its_separators(self):
        for said in SSNS:
            with self.subTest(said=said):
                kept = identity.numbers_out(said)
                self.assertNotIn("432", kept)
                self.assertNotIn("987", kept)

    def test_one_in_your_setup_is_said_and_left_out(self):
        for said in SSNS:
            with self.subTest(said=said):
                self.assertTrue(identity.has_number(f"Bad left knee. {said}"))
                kept = profile.scrub(f"Bad left knee. {said}")
                self.assertIn("Bad left knee.", kept)
                self.assertNotIn("432", kept)


class IdWordTest(unittest.TestCase):
    def test_an_id_after_its_word_goes_whatever_follows(self):
        for said in IDS:
            with self.subTest(said=said):
                number = said.split()[2]
                self.assertNotIn(number, identity.numbers_out(said))

    def test_a_count_after_a_label_alone_keeps_its_unit(self):
        self.assertIn("50 lb limit", identity.numbers_out("Hernia patient: 50 lb limit"))


if __name__ == "__main__":
    unittest.main()
