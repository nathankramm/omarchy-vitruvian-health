"""Every form the README says is left out is left out (round 30, M21). "+33 1 23 45 67 89", "sw1a 1aa",
"30.2672 -97.7431", "Member: 4821", "MRN 4821" and "Policy 4821-A" were kept, and "member ID ABC-12345-XY" kept
"ABC--XY", all of it in plan-brief.json, and the form said nothing was left out. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save

KEPT_BEFORE = (
    "+33 1 23 45 67 89",
    "+34 612 34 56 78",
    "sw1a 1aa",
    "30.2672 -97.7431",
    "Member: 4821",
    "member 4821",
    "patient 4821",
    "Policy 4821-A",
    "MRN 4821",
    "member ID ABC-12345-XY",
)


class ListedFormsTest(unittest.TestCase):
    def test_none_reaches_the_brief(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        place = "Golds Gym, Austin TX, " + ", ".join(KEPT_BEFORE[:4])
        setup = {
            **HOME_GYM,
            "where": {"kind": "gym", "place": place},
            "experience": {"level": "new", "note": ", ".join(KEPT_BEFORE[4:])},
        }
        out, code = profile_save(home, setup)
        self.assertEqual(code, 0, out)
        self.assertTrue(out["dropped"], out)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        for typed in ("+33", "1aa", "30.2672", "4821", "12345", "ABC-"):
            with self.subTest(typed=typed):
                self.assertNotIn(typed, text)

    def test_a_count_after_a_label_word_stays(self):
        from vitruvian import profile

        for text in ("Family member 2 days a week", "My record 315 lb deadlift", "+2 reps"):
            with self.subTest(text=text):
                self.assertEqual(profile.scrub(text, profile.HEALTH_STREET), text)


class RoundThirtyThreeTest(unittest.TestCase):
    """Round 33, M14: "sw1a1aa", "30.27, -97.74", "Policy 12-A", "Record: 5512" and "123.45.6789" were saved as typed,
    with no notice, though the README lists each form."""

    def test_each_is_left_out_with_a_notice(self):
        for form in ("sw1a1aa", "30.27, -97.74", "Policy 12-A", "Record: 5512", "123.45.6789"):
            with self.subTest(form=form):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                setup = {**HOME_GYM, "where": {"kind": "gym", "place": f"Iron Works {form}"}}
                out, code = profile_save(home, setup)
                self.assertEqual(code, 0, out)
                self.assertTrue(out["dropped"], out)
                with open(os.path.join(home, "training-profile.json"), encoding="utf-8") as f:
                    saved = json.load(f)["where"]["place"]
                self.assertNotIn(form, saved)
                self.assertTrue(saved.startswith("Iron Works"), saved)


if __name__ == "__main__":
    unittest.main()
