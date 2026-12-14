"""Ask your agent speaks plainly (round 70, the owner's Ask session): the skills forbid repeating a field, a code or a
rule's name, and nothing they hand the agent to say leaks one. The brief's own words are test_plain_brief's."""

import os
import re
import unittest

import helpers
from test_plain_brief import leaks

# the words, from the repo: CI's copy of the engine holds only what runs (D450)
SKILLS = os.path.join(helpers.REPO, "agents", "skills")


class SkillTest(unittest.TestCase):
    def text(self, *parts):
        with open(os.path.join(SKILLS, *parts), encoding="utf-8") as f:
            return " ".join(f.read().split())

    def test_each_says_to_speak_plainly(self):
        self.assertIn("**Never a field, a code or a rule's name.**", self.text("vitruvian-ask", "SKILL.md"))
        self.assertIn("**Plain words to the user.**", self.text("vitruvian-rules.md"))
        self.assertIn(
            "Never a field's name, a code or a value as it is stored", self.text("vitruvian-coach", "SKILL.md")
        )

    def test_nothing_it_says_to_say_leaks(self):
        """Every phrase the skill hands the agent to say, but the ones it says never to."""
        for name in (("vitruvian-ask", "SKILL.md"), ("vitruvian-rules.md",)):
            text = self.text(*name)
            for m in re.finditer(r'"([^"]+)"', text):
                # a phrase in a clause that says not to say it: from the clause's start to the phrase
                clause = re.split(r"[.:;!?]\s", text[: m.start()])[-1].lower()
                if re.search(r"\b(not|never)\b", clause):
                    continue
                with self.subTest(skill=name[0], said=m.group(1)):
                    self.assertEqual(leaks(m.group(1)), [])


if __name__ == "__main__":
    unittest.main()
