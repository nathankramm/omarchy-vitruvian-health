"""A plan on file with no setup saved (a record restored, or its setup file taken away) stopped every view with
"Vitruvian's engine hit a problem": the checked line read the missing setup's Limits. It reads none now, and the card
answers. Found writing round 36's M15 test. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios


class PlanWithoutSetupTest(unittest.TestCase):
    def test_the_card_answers(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        os.makedirs(os.path.join(home, "plans"), mode=0o700)
        with open(os.path.join(home, "plans", "2026-10-01.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 8, "start_date": "2026-10-01", "focus": ["waist"], "sessions": [], "summary": "x"}, f)
        card, code = helpers.run(home, "card", check=False)
        self.assertEqual(code, 0, card)
        self.assertIn("plan", card)


if __name__ == "__main__":
    unittest.main()
