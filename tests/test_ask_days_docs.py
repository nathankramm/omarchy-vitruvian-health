"""The README and Definitions say what Ask your agent may change (round 70): the training days, only after the person's
yes, with Undo; nothing else in Your setup changes that way; which days stays on the computer with Your setup."""

import os
import unittest

import helpers
from test_coach import coach_home


def readme():
    # from the repo: CI's copy of the engine holds only what runs (D450)
    with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
        return " ".join(f.read().split())


class ReadmeTest(unittest.TestCase):
    def test_ask_changes_the_days_after_a_yes_with_undo(self):
        text = readme()
        for words in (
            "It can change your training days too, only after your yes in its chat, and the window shows the change"
            " with **Undo** and **Keep** until you choose.",
            "Only your yes in your next message changes them, and only the days a week and which days: nothing else in"
            " Your setup changes this way",
            "with **Undo**, which puts back exactly what was there and leaves the plan as it is",
        ):
            with self.subTest(words=words[:40]):
                self.assertIn(words, text)

    def test_it_stays_until_you_choose(self):
        # Round 71 (item 64): the line stays past the plan for the new days; Undo says what the plan still has.
        text = readme()
        for words in (
            '("Your setup is back to 3 days a week. Your plan still has 4 days." with **Rewrite plan**)',
            "It stays until you choose one, or save Your setup yourself",
            "with the days of the week only when you named them",
            "A plan with no set days says how to handle a missed day.",
        ):
            with self.subTest(words=words[:40]):
                self.assertIn(words, text)
        self.assertNotIn("It goes once the plan for the new days passes", text)

    def test_which_days_stays_on_the_computer(self):
        self.assertIn("like the rest of Your setup it stays on your computer", readme())


class DefinitionsTest(unittest.TestCase):
    def test_the_term(self):
        rows = helpers.run(coach_home(), "card")[0]["reference"]["terms"]["rows"]
        said = [r["text"] for r in rows if r["text"].startswith("Training days:")]
        self.assertEqual(len(said), 1, [r["text"][:30] for r in rows])
        for words in (
            "kept on your computer with the rest of Your setup",
            "Ask your agent can change them only after your yes in its chat; the window then says so with Undo.",
            "Nothing else in Your setup changes that way.",
        ):
            self.assertIn(words, said[0])


if __name__ == "__main__":
    unittest.main()
