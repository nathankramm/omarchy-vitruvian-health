"""The README's Ask your agent (D524–D528): what the agent gets, the web without the person's numbers, a plan change
through the check, and the same privacy line as Make a plan."""

import os
import unittest

import helpers


def readme():
    with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.split())


def section(text, heading):
    """A section's own text, from its heading to the next heading of its level or above."""
    start = text.index(heading + "\n")
    rest = text[start + len(heading) :]
    ends = [i for i in (rest.find("\n## "), rest.find("\n### ")) if i >= 0]
    return rest[: min(ends)] if ends else rest


class SectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = readme()
        cls.ask = flat(section(cls.text, "### Ask your agent"))

    def test_under_using_vitruvian_before_definitions(self):
        self.assertLess(self.text.index("## Using Vitruvian"), self.text.index("### Ask your agent"))
        self.assertLess(self.text.index("### Ask your agent"), self.text.index("## Definitions"))

    def test_one_click_beside_add_and_make_a_plan(self):
        self.assertIn(
            "**Ask your agent** sits beside **Add a document** on every tab, and in the right-click menu beside **Make"
            " a plan**.",
            self.ask,
        )
        self.assertIn('it greets you with "What would you like to know?"', self.ask)

    def test_what_your_agent_gets(self):
        self.assertIn("**What your agent gets.**", self.ask)
        self.assertIn("The trends are Vitruvian's, never your agent's arithmetic", self.ask)
        self.assertIn(
            "Vitruvian's read-only commands, which print numbers from your record and change nothing", self.ask
        )

    def test_the_web_without_your_numbers(self):
        self.assertIn("It never puts your numbers or health details in a search", self.ask)
        self.assertIn("prices and availability come from the web as of today", self.ask)
        self.assertIn("they say when they can't look something up", self.ask)

    def test_a_plan_change_through_the_check(self):
        self.assertIn("**A plan change goes through the check.**", self.ask)
        self.assertIn("until Vitruvian's check passes; then it is on the Plan tab", self.ask)

    def test_the_privacy_line(self):
        self.assertIn(
            "What your agent reads goes to its provider under your account with them, or with Omarchy's local model to "
            "the computer that runs it, as for Make a plan (see What leaves your computer).",
            self.ask,
        )


class PrivacyTest(unittest.TestCase):
    def test_what_leaves_your_computer(self):
        leaves = flat(section(readme(), "### What leaves your computer"))
        self.assertIn("- **Ask your agent:** your whole record (every saved value with its date", leaves)
        self.assertIn("never with your numbers or health details", leaves)
        self.assertIn("it sends the gym's name and town to the search service your agent uses", leaves)

    def test_what_it_does(self):
        does = flat(section(readme(), "## What it does"))
        self.assertIn("- **Ask your agent.** It asks first: it names the agent that will get your whole record", does)


if __name__ == "__main__":
    unittest.main()
