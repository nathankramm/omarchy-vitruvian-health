"""The README says Ask your agent and Make a plan ask first (round 69, the marketplace review of 0.1.14): the line that
names the agent, what it gets and who else receives it, its link and Cancel, from the window and from the menu."""

import os
import unittest

import helpers
from test_ask_readme import flat, readme, section


class ReadmeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = readme()
        cls.leaves = flat(section(cls.text, "### What leaves your computer"))
        cls.ask = flat(section(cls.text, "### Ask your agent"))

    def test_what_leaves_says_it_asks_first(self):
        self.assertIn(
            "Before Make a plan or Ask your agent opens your agent, a box under the window's header asks first, "
            "every time: it names the agent, lists what it gets from your record, and says who else receives it.",
            self.leaves,
        )
        self.assertIn("**Cancel**, Esc, closing the window or a minute without a click opens nothing.", self.leaves)
        self.assertIn(
            "The right-click menu's Make a plan and Ask your agent open the window on that same box.", self.leaves
        )

    def test_each_provider_as_the_engine_says_it(self):
        self.assertIn(
            "Claude sends it to Anthropic, Codex to OpenAI, Antigravity and Gemini to Google and Grok to xAI, unless "
            "you set that agent up with another provider.",
            self.leaves,
        )
        self.assertIn('"If OpenCode uses a hosted model, that provider receives it."', self.leaves)

    def test_the_providers_are_the_engines(self):
        """Every maker the README names is one the engine names, for the same agent."""
        path = os.path.join(helpers.ENGINE_ROOT, "python", "vitruvian", "consent.py")
        self.assertTrue(os.path.exists(path), "the engine names each agent's maker in consent.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for pair in (
            '"claude": "Anthropic"',
            '"codex": "OpenAI"',
            '"agy": "Google"',
            '"gemini": "Google"',
            '"grok": "xAI"',
        ):
            self.assertIn(pair, source)

    def test_ask_your_agent_quotes_its_line(self):
        # one prompt for every choice (round 70): a box with real buttons
        self.assertIn("A click asks first, in a box under the header, every time:", self.ask)
        self.assertIn(
            'Claude sends it to Anthropic, unless you set Claude up with another provider.", with **Ask** and'
            " **Cancel** buttons.",
            self.ask,
        )
        self.assertIn("Only **Ask** (or Enter) writes your record for the agent and opens the agent it named", self.ask)
        self.assertNotIn("One click opens", self.ask)

    def test_make_a_plan_says_it_too(self):
        plan = flat(section(self.text, "### Make a plan"))
        self.assertIn("only **Make a plan** there writes the brief and opens it", plan)


if __name__ == "__main__":
    unittest.main()
