"""Round 63, item E: the plan is the person's agent's at its own settings. The README says a higher reasoning setting
may give a more careful plan and takes longer; Vitruvian and its skills set none."""

import os
import re
import unittest

import helpers

SAID = (
    "Your plan is written by your own agent at its own settings. A higher reasoning setting may give a more careful "
    "plan, and takes longer."
)
# what would set an agent's reasoning: a flag or a config key, in any agent's spelling
SETS_REASONING = re.compile(r"--effort|reasoning[_ -]effort|--thinking|model_reasoning|think(?:ing)?[_-]budget", re.I)


def text(*parts):
    with open(os.path.join(helpers.REPO, *parts), encoding="utf-8") as f:
        return f.read()


class AgentSettingsSaidTest(unittest.TestCase):
    def test_the_readme_says_it_beside_make_a_plan(self):
        readme = " ".join(text("README.md").split())
        self.assertIn(SAID, readme)
        section = readme[readme.index("### Make a plan") :]
        self.assertLess(section.index(SAID), 2000)

    def test_neither_vitruvian_nor_its_skills_set_one(self):
        for parts in (
            ("python", "vitruvian", "launch.py"),
            ("python", "vitruvian", "agent.py"),
            ("agents", "skills", "vitruvian-intake", "SKILL.md"),
            ("agents", "skills", "vitruvian-coach", "SKILL.md"),
            ("agents", "skills", "vitruvian-rules.md"),
        ):
            with self.subTest(file="/".join(parts)):
                self.assertIsNone(SETS_REASONING.search(text(*parts)))


if __name__ == "__main__":
    unittest.main()
