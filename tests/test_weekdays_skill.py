"""Make a plan puts the days on Your setup's days once it names them (round 70): the coach skill reads the brief's
`training_days` and opens each day with its weekday, as plan-check holds it to."""

import os
import unittest

import helpers

COACH = os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md")


def text(path):
    with open(path, encoding="utf-8") as f:
        return " ".join(f.read().split())


class CoachSkillTest(unittest.TestCase):
    def test_it_reads_the_days(self):
        said = text(COACH)
        self.assertIn("`training_days`: the days of the week Your setup trains on, by name", said)
        self.assertIn("not in the brief when none are set", said)

    def test_it_puts_the_sessions_on_them(self):
        said = text(COACH)
        self.assertIn('each session\'s `name` opens with its day ("Monday: upper body")', said)
        self.assertIn("in the week's order, Monday first; plan-check refuses a day Your setup doesn't name", said)
        self.assertIn('With none, name them "Day 1: …".', said)


if __name__ == "__main__":
    unittest.main()
