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
        self.assertIn('With none, name them "Day 1: …" to "Day N: …", in order', said)

    def test_with_no_days_a_missed_day_line(self):
        # Round 71 (item 64): a plan with no weekdays says how to shift a missed day.
        said = text(COACH)
        self.assertIn(
            "add one habit in the plan's own voice on doing the days in order and on a missed day, for example \"Do "
            'the days in order. If you miss one, do it at your next chance and keep going."',
            said,
        )
        self.assertIn("It counts beside the habits, not among their three", said)
        self.assertIn('"Do the days in order. If you miss one, do it at your next chance and keep going."],', said)

    def test_a_new_number_of_days_rewrites_the_week(self):
        said = text(COACH)
        for words in (
            "When the setup's days a week differ from `previous_plan`'s number of sessions, rewrite the whole week "
            "for the new count: spread each focus site's weekly sets across all the days, and keep each muscle off "
            "back-to-back days where the order allows.",
            "Never keep the old days as they were and add a day, or drop the last one.",
        ):
            self.assertIn(words, said)


if __name__ == "__main__":
    unittest.main()
