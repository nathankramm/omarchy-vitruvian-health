"""Audit round 1 (2026-10-30): the engine's wording and the one-name-per-state rule, on the
sample (D93–D103)."""

import os
import shutil
import tempfile
import unittest

import helpers
import scenarios


def sample_card(*args):
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    card, _ = helpers.run(home, *args, "card")
    return card


class AuditRoundOneTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = sample_card()

    def test_body_has_no_phase(self):
        """D137 replaces D109 on Body: facts only (fat to lose, muscle to build, the table)."""
        self.assertNotIn("phase", self.card["body"])
        self.assertEqual([h["label"] for h in self.card["body"]["headline"]], ["Fat to lose", "Muscle to build"])

    def test_the_sample_says_its_source_once(self):
        self.assertEqual(self.card["body"]["headline_source"], "both from your Oct 21 DEXA scan and your weight since")

    def test_no_rate_and_no_engine_targets(self):
        """D120 replaces D94 and D105: no rate, no calorie nudge, no engine calorie target."""
        shown = str(self.card["plan"])
        for gone in ("Pace", "% of body weight", "Calories updated", "a starting point"):
            self.assertNotIn(gone, shown)
        self.assertNotIn("levers", self.card["plan"])

    def test_one_name_per_state(self):
        """D122: Make a plan, on the Plan tab and in the right-click menu only."""
        menu = {i["id"]: i["label"] for i in self.card["menu"]["items"]}
        self.assertEqual(self.card["coach"]["label"], "Make a plan")
        self.assertEqual(menu["coach"], "Make a plan")
        self.assertNotIn("coach", self.card["dropdown"])

    def test_a_blocked_make_a_plan_keeps_its_name(self):
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample-review")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample-review"), home)
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["coach"]["enabled"])
        self.assertEqual(card["coach"]["label"], "Make a plan")

    def test_the_weight_box_shows_the_last_weight(self):
        self.assertEqual(self.card["dropdown"]["weight"]["placeholder"], "Last 199.8")

    def test_no_weight_no_placeholder(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["dropdown"]["weight"]["placeholder"], "")

    def test_a_full_week_drops_the_day_count(self):
        self.assertEqual(self.card["body"]["weight"]["label"], "Weight, 7-day average")

    def test_onboarding_names_the_reference_height_in_your_units_first(self):
        us = self.card["onboarding"]
        self.assertEqual(
            us["height_intro"],
            "Enter your height. Vitruvian's ideal is one male build, defined at 5′11″ (1.80 m) "
            "and scaled to your height.",
        )
        self.assertEqual(us["height_button"], "Next")
        metric = sample_card("--units", "metric")["onboarding"]["height_intro"]
        self.assertIn("defined at 1.80 m (5′11″)", metric)


if __name__ == "__main__":
    unittest.main()
