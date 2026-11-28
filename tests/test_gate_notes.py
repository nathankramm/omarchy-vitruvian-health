"""A gate lab's note is a condition, so it is in the brief only when the lab is outside its range or the range is
unknown (round 28, review "Mine": a normal TSH of 2.1 carried "Outside the lab's range: refer to a doctor").
Every lab is synthetic."""

import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save, read


def brief_with_tsh(value, lab_range):
    home = helpers.new_home()
    lab = helpers.entry("tsh", value, scenarios.d(5), "document", unit="mIU/L", lab_range=lab_range)
    helpers.write_index(home, scenarios.mockup() + [lab])
    profile_save(home, HOME_GYM)
    helpers.run(home, "plan-brief")
    return next(r for r in read(home, "plan-brief.json")["labs"] if r["id"] == "tsh")


class GateNoteTest(unittest.TestCase):
    def test_a_normal_tsh_carries_no_note(self):
        self.assertEqual(brief_with_tsh(2.1, "0.4-4.0")["note"], "")

    def test_a_high_tsh_carries_it(self):
        self.assertTrue(brief_with_tsh(6.0, "0.4-4.0")["note"].startswith("Outside the lab's range"))

    def test_with_no_range_the_fallback_reads_it(self):
        """Round 29 (review #14): TSH has a fallback, 0.45–4.5 mIU/L, so 2.1 with no printed range is in it."""
        self.assertEqual(brief_with_tsh(2.1, None)["note"], "")
        self.assertTrue(brief_with_tsh(6.0, None)["note"].startswith("Outside the lab's range"))


if __name__ == "__main__":
    unittest.main()
