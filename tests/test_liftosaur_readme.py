"""Round 78, item 94: the README says Liftosaur gets the training days alone, that Copy program text goes through its
web editor to a free account and the phone, that the text can't bring an exercise of the person's own, and what
leaves the computer with each way."""

import unittest

from test_hae_readme import flat, readme, section

KEPT = "Your progression and habits stay in Vitruvian; Liftosaur gets the training days."


class LiftosaurReadmeTest(unittest.TestCase):
    def setUp(self):
        self.text = flat(readme())

    def test_the_paragraph_names_both_ways(self):
        self.assertIn("a code to scan, **Copy link** and **Copy program text**", self.text)
        self.assertIn(
            "Or, with a free Liftosaur account, open liftosaur.com/planner on a computer, choose **Full Program**, "
            "paste the program text over what is there and choose **Add this program to your account**: it appears in "
            "Liftosaur on your phone.",
            self.text,
        )
        self.assertIn(KEPT, self.text)
        self.assertIn("the program text can't bring one, so add it in Liftosaur first", self.text)

    def test_what_leaves_says_no_progression_or_habit(self):
        leaves = flat(section(readme(), "What leaves your computer"))
        self.assertIn("no progression, habit, measurement, lab, Limits, food line or summary", leaves)
        self.assertNotIn("with the progression lines and the habits", leaves)
        self.assertIn(
            "The program text goes to Liftosaur when you paste it into its web editor and save it to your account.",
            leaves,
        )

    def test_only_the_persons_click_copies(self):
        """D590, the marketplace review of #18936: an agent's run can't put the plan or the record on the clipboard."""
        leaves = flat(section(readme(), "What leaves your computer"))
        self.assertIn("Only your click in the window copies it; your agent can't.", leaves)
        self.assertIn("Only your click copies either; your agent can't.", leaves)

    def test_what_leaves_says_the_picker_sends_nothing(self):
        leaves = flat(section(readme(), "What leaves your computer"))
        self.assertIn("Choose files… only tells Vitruvian which files you picked.", leaves)


if __name__ == "__main__":
    unittest.main()
