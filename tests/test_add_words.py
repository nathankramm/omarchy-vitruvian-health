"""Add a document names what Vitruvian reads itself and what goes to the agent (round 26, item 3, D240), and its
privacy paragraph stays exactly true for a zip."""

import os
import unittest

import helpers


def add_picker():
    with open(os.path.join(helpers.REPO, "qml", "views", "AddPicker.qml"), encoding="utf-8") as f:
        return f.read()


def privacy():
    """Add a document's privacy paragraph, as the readers verb gives it to the view (round 69)."""
    out, _ = helpers.run(helpers.new_home(), "readers")
    return out.get("privacy", "")


class WordsTest(unittest.TestCase):
    def test_it_names_the_four_exports_and_any_other_zip(self):
        self.assertIn(
            "Apple Health, Health Auto Export, Health Connect and WHOOP exports are read by Vitruvian itself; any "
            "other zip goes to your agent.",
            add_picker(),
        )

    def test_it_says_what_the_agent_sees_of_a_zip(self):
        """The paragraph is the engine's since round 69, with the agent by name."""
        text = privacy()
        self.assertIn("A zip that isn't an export is the same: Claude reads every document and data file in it.", text)
        self.assertIn("A document sent to Claude is different: Claude reads all of it, including your name", text)

    def test_what_the_agent_sees_includes_limits(self):
        """Review E11: the Limits you set reach the agent with Your setup (round 26, item 9)."""
        self.assertIn("Claude sees your measurements, labs, age, where you train and the Limits you set.", privacy())

    def test_the_readme_says_the_coach_may_search_for_the_gym(self):
        """Review E5: the coach may look up the gym on the web; the privacy section says so (round 26, item 9)."""
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            readme = " ".join(f.read().split())
        self.assertIn("it may look up your gym's own website for its equipment", readme)
        self.assertIn("where you train and the Limits you set included", readme)

    def test_whoops_steps_are_the_owners_own(self):
        """Round 26 left WHOOP's steps out, its help page refusing every fetch; round 28 has the owner's own path,
        checked in his app (tests/test_whoop_steps.py)."""
        out, _ = helpers.run(helpers.new_home(), "card")
        titles = [row["title"] for row in out["onboarding"]["add_exports"]]
        self.assertIn("WHOOP: data export (the zip WHOOP emails you)", titles)


if __name__ == "__main__":
    unittest.main()
