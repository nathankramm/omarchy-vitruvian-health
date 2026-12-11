"""Round 62, R62-3 and R62-4: an agent proposed a Prior column's older result as the current one, and a visit note's
family history as the person's own. The intake skill says which result to read and that family history is left out,
and that a patient's details never go into a label or the notes (R62-7)."""

import os
import unittest

import helpers

SKILL = os.path.join(helpers.REPO, "agents", "skills", "vitruvian-intake", "SKILL.md")


def skill_text():
    with open(SKILL, encoding="utf-8") as f:
        return " ".join(f.read().split())


class IntakeSkillRound62Test(unittest.TestCase):
    def test_a_prior_column_is_never_proposed(self):
        self.assertIn(
            "A Prior, Previous or Cumulative column holds older results: propose only the current result, with its "
            "own date.",
            skill_text(),
        )

    def test_family_history_is_left_out(self):
        self.assertIn("Family history is about someone else: leave it out.", skill_text())

    def test_a_patients_details_stay_out_of_labels_and_notes(self):
        self.assertIn("Never copy them into a label or `notes`.", skill_text())


if __name__ == "__main__":
    unittest.main()
