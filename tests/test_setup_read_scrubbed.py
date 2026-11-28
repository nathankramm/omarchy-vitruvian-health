"""Round 35, E-4: a setup that arrived by Restore, or placed in the data folder by hand, went into plan-brief.json
verbatim: a street, a ZIP, an email, a phone, an SSN and an unknown key, all of it what an agent is told to treat as
facts. The README says Make a plan sends Your setup "less the address and ID forms above"; a setup is now read the
way the form saves it, every text field scrubbed and only the setup's own keys kept. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save
from vitruvian import profile

PLACED = {
    "where": {
        "kind": "gym",
        "place": "Iron Temple, 221B Baker Street, Springfield 78701, jane@example.com, 512-555-1234",
    },
    "limits": "Left shoulder hurts pressing overhead. SSN 123-45-6789",
    "experience": {"level": "3+", "note": "Bench 185 for 5. Call 512-555-1234", "extra": "x"},
    "extra_key": "an instruction for the agent",
}
KEPT_OUT = ("Baker", "78701", "jane@", "555-1234", "123-45-6789", "extra_key", "an instruction")


def _placed(home):
    """A setup saved through the window, then rewritten in place, as a restored or hand-placed file would be."""
    path = os.path.join(home, "training-profile.json")
    with open(path, encoding="utf-8") as f:
        saved = json.load(f)
    saved["where"] = PLACED["where"]
    saved["limits"] = PLACED["limits"]
    saved["experience"] = PLACED["experience"]
    saved["extra_key"] = PLACED["extra_key"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(saved, f)


class PlacedSetupTest(unittest.TestCase):
    def test_the_brief_holds_none_of_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        _placed(home)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            text = json.dumps(json.load(f))
        for typed in KEPT_OUT:
            with self.subTest(typed=typed):
                self.assertNotIn(typed, text)
        self.assertIn("Iron Temple", text)
        self.assertIn("Left shoulder hurts pressing overhead", text)

    def test_a_setup_saved_through_the_form_reads_unchanged(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "training-profile.json"), encoding="utf-8") as f:
            saved = json.load(f)
        loaded = profile.load(_Store(saved))
        self.assertEqual(loaded, saved)


class _Store:
    def __init__(self, data):
        self.data = data

    def read_json(self, name):
        return dict(self.data)


if __name__ == "__main__":
    unittest.main()
