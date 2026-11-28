"""The agent never reads a value stored before (round 28, review E4): proposal-check told it "LDL-C 250 → 40 mg/dL since
Nov 10". The person sees that in Review; the agent sees only that a large change waits there. Every value is
synthetic."""

import json
import unittest

import helpers
from test_lab_range_data import person, propose
from vitruvian import verbs_add


class AgentSeesLessTest(unittest.TestCase):
    def test_a_large_change_hides_the_earlier_value(self):
        home = person()
        out, _ = propose(home, "<100", value="250")
        self.assertEqual(out["saved"], 1, out)
        out, _ = propose(home, "<100", value="40")
        rows = out["rows"]
        self.assertEqual([r["status"] for r in rows], ["check"])
        self.assertEqual(rows[0]["reason"], verbs_add.CHANGED_FOR_AGENT)
        self.assertNotIn("250", json.dumps(rows))

    def test_review_still_shows_it_to_the_person(self):
        home = person()
        propose(home, "<100", value="250")
        propose(home, "<100", value="40")
        review = helpers.run(home, "card")[0]["review"]
        self.assertIn("250", json.dumps(review))


if __name__ == "__main__":
    unittest.main()
