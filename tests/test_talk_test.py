"""The talk test in Definitions (D184): the plans already use its cues, and a reader met them unexplained
(Stage 8: P3, P4). One entry, in the plans' words, with two verified sources. It suits steady efforts more
than hard intervals (Reed & Pipe 2014), so its cues stay on steady work (D185). It defines exactly the cues
a plan's line can show, no more and no fewer (D186)."""

import os
import re
import unittest

import helpers
import scenarios
from vitruvian import dose, reference

LINE = "Easy: you can talk in full sentences. Moderate: a few words at a time."


class TalkTestTermTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        cls.rows = helpers.run(home, "card")[0]["reference"]["terms"]["rows"]
        cls.row = next(r for r in cls.rows if LINE in r["text"])

    def test_it_is_one_entry(self):
        self.assertEqual(sum("full sentences" in r["text"] for r in self.rows), 1)

    def test_it_names_what_it_is(self):
        self.assertIn("Talk test", self.row["text"])

    def test_it_matches_the_cues_the_plans_use(self):
        self.assertIn("full sentences", dose.TALK["easy"])
        self.assertIn("full sentences", self.row["text"])

    def test_it_defines_every_cue_a_steady_line_shows(self):
        for effort, shown in dose.TALK.items():
            cue = re.search(r"\((.+)\)", shown).group(1)
            self.assertIn(f"{effort.capitalize()}:", self.row["text"])
            self.assertIn(cue, self.row["text"])

    def test_it_defines_no_cue_a_plan_never_shows(self):
        """An interval's work just says "hard": the talk test doesn't reach it (D185)."""
        named = re.findall(r"(\w+):", self.row["text"])
        self.assertEqual(named, [effort.capitalize() for effort in dose.TALK])
        self.assertNotIn("word or two", self.row["text"])

    def test_it_says_it_is_for_steady_efforts(self):
        self.assertTrue(self.row["text"].startswith("Talk test, for steady efforts."), self.row["text"])

    def test_both_sources_show(self):
        self.assertIn("PMID 35507232", self.row["evidence"])
        self.assertIn("PMID 25010379", self.row["evidence"])

    def test_one_is_from_2016_or_later_and_each_is_on_file(self):
        term = next(t for t in reference.sources()["terms"] if t["id"] == "talk_test")
        self.assertEqual(len(term["citations"]), 2)
        self.assertIn("2022", term["citations"][0]["cite"])
        for citation in term["citations"]:
            self.assertTrue(citation["finding"])


class CuesTest(unittest.TestCase):
    """Reed & Pipe: the talk test may not be practical for high-intensity intervals."""

    INTERVAL = {"minutes": 15, "effort": "intervals", "hard_s": 60, "easy_s": 90}

    def test_an_intervals_bout_says_only_hard(self):
        self.assertEqual(dose.text(self.INTERVAL, "cardio"), "15 min · 6 rounds of 60 s hard, 90 s easy")

    def test_no_talk_cue_rides_on_an_interval(self):
        line = dose.text(self.INTERVAL, "cardio")
        for words in ("word", "sentences", "talk"):
            self.assertNotIn(words, line)

    def test_a_steady_effort_keeps_its_cue(self):
        self.assertEqual(dose.text({"minutes": 30, "effort": "easy"}, "cardio"), "30 min · easy pace (full sentences)")
        self.assertEqual(
            dose.text({"minutes": 20, "effort": "moderate"}, "cardio"), "20 min · moderate pace (a few words at a time)"
        )

    def test_the_skill_keeps_the_cues_on_steady_efforts(self):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertIn("The talk test is for steady efforts", text)


if __name__ == "__main__":
    unittest.main()
