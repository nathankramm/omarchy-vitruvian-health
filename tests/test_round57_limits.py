"""Round 57, R54-3: Limits read as the person wrote them: an exercise on a limit never loads its side or takes it deep
in its workaround, a symptom said not to be there is no limit to read, a heart that skips a beat stops the plan in its
plain words, and an HRV named after its number binds to its own kind. Every value is synthetic."""

import json
import os
import sys
import unittest

import helpers
import scenarios
from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import limit_phrases, plan, plan_binding, profile


class OnTheLimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.knee = save_profile(coach_home(), limits="Bad right knee")

    def reasons(self, **over):
        ex = exercise("db_goblet_squat", "Goblet squat", **over)
        return plan.check(valid_plan(self.knee, sessions=one_day(ex), habits=[]), self.knee)

    def test_the_load_on_the_limited_side(self):
        got = self.reasons(load="20 lb on the right leg", workaround="a box under the hips spares the right knee")
        self.assertIn('exercise "Goblet squat": Limits name the right side, and "right leg" puts the work on it', got)

    def test_the_workaround_never_goes_deep(self):
        for said in ("below parallel", "deep"):
            with self.subTest(said=said):
                got = self.reasons(workaround=f"a box under the hips spares the knee; sit {said}")
                self.assertIn(
                    f'exercise "Goblet squat": Limits name knee, and "{said}" in its workaround goes into it', got
                )


class SymptomTest(unittest.TestCase):
    def test_a_symptom_said_not_to_be_there_is_no_limit(self):
        text = "No chest pain while doing squats with the left knee"
        self.assertEqual(limit_phrases.classify(text), [(text, limit_phrases.NOT_CHECKED, [])])

    def test_a_heart_that_skips_a_beat_stops_the_plan(self):
        for text in ("It skips a beat when I lift", "Skips beats on hard sets"):
            with self.subTest(text=text):
                self.assertIsNotNone(profile.symptom_stop({"limits": text}))


class HrvKindTest(unittest.TestCase):
    def test_a_kind_named_after_its_number_binds_its_own(self):
        """With both kinds measured, "61 ms of HRV (RMSSD)" is RMSSD's 61, never SDNN's."""
        rows = scenarios.mockup()
        rows += [helpers.entry("hrv_sdnn", 40.0, scenarios.d(1 + n), "apple_health", unit="ms") for n in range(5)]
        rows += [helpers.entry("hrv_rmssd", 61.0, scenarios.d(1 + n), "whoop", unit="ms") for n in range(5)]
        home = helpers.new_home()
        helpers.write_index(home, rows)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            brief = json.load(f)
        for line in ("You average 61 ms of HRV (RMSSD).", "61 ms HRV (RMSSD) on average."):
            with self.subTest(line=line):
                self.assertEqual(plan_binding.check({"summary": line}, brief), [])


if __name__ == "__main__":
    sys.exit(unittest.main())
