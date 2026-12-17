"""Round 64, item 1 (the owner's decision: "we trust the agents", "just flagged show up"): a photo, a scan and the local
model's read save every value that passes every check, as a text PDF read by the default agent does. Only a value
something is actually wrong with waits: outside its plausible range, not a number, a leading zero, a label naming
another person, one the agent was unsure of, a big jump from the last result, or a date that reads both ways with
nothing to settle it. Round 62's synthetic documents (tests/fixtures/round62)."""

import json
import os
import unittest

import helpers
import scenarios
from test_add import check, row, write_proposal
from test_local_reader import BIG, Models

ROUND62 = os.path.join(helpers.FIXTURES, "round62")
PHOTO = os.path.join(ROUND62, "IMG_20261030_184417.jpg")
SCAN = os.path.join(ROUND62, "Scan_2026-11-01_0915.pdf")
TEXT = os.path.join(ROUND62, "CDP_Results_2026-11-03.pdf")
ROWS = [
    row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL"),
    row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL"),
    row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL"),
]


def added(document, agent=None, env=None):
    """A folder with a height and this document added; returns (home, request_id, env)."""
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    env = dict(env or {})
    if agent:
        path = os.path.join(home, "..", "agent-" + agent)
        with open(path, "w", encoding="utf-8") as f:
            f.write(agent + "\n")
        env["VITRUVIAN_AGENT_FILE"] = path
    out, code = helpers.run(home, "add", document, env=env)
    assert code == 0, out
    return home, out["request_id"], env


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


def request(home):
    with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
        return json.load(f)


class OnlyFlaggedTest(unittest.TestCase):
    def models(self):
        """The local model's stand-ins, for a default agent of the local model: one to open (round 75)."""
        models = Models(self)
        models.last(BIG)
        return models.env()

    def read(self, document, agent=None, rows=ROWS):
        home, rid, env = added(document, agent, self.models() if agent == "local" else None)
        write_proposal(home, rid, rows)
        out, code = check(home)
        self.assertEqual(code, 0, out)
        return home, rid, out, env

    def test_a_photo_whose_values_all_pass_saves_them_all(self):
        home, _, out, _ = self.read(PHOTO)
        self.assertEqual((out["saved"], out["waiting"]), (3, 0))
        self.assertEqual([e["value"] for e in saved(home)], [104, 52, 88])
        self.assertEqual([e["approved_via"] for e in saved(home)], ["auto"] * 3)

    def test_a_scan_with_no_text_saves_as_a_text_pdf_does(self):
        home, _, out, _ = self.read(SCAN)
        self.assertEqual((out["saved"], out["waiting"]), (3, 0))

    def test_the_local_model_s_read_saves_as_any_agent_s(self):
        home, _, out, _ = self.read(TEXT, agent="local")
        self.assertEqual((out["saved"], out["waiting"]), (3, 0))

    def test_no_request_is_marked_risky(self):
        for document, agent in ((PHOTO, None), (SCAN, None), (TEXT, "local")):
            with self.subTest(document=os.path.basename(document), agent=agent):
                home, _, _ = added(document, agent, self.models() if agent == "local" else None)
                self.assertNotIn("risky", request(home))

    def test_a_text_pdf_with_one_leading_zero_holds_only_that_one(self):
        rows = ROWS + [row(4, "hs_crp", "HS CRP", "04", "mg/L")]
        home, _, out, _ = self.read(TEXT, rows=rows)
        self.assertEqual((out["saved"], out["waiting"]), (3, 1))
        self.assertEqual(sorted(e["metric"] for e in saved(home)), ["hdl_c", "ldl_c", "triglycerides"])

    def test_a_photo_with_one_flagged_value_saves_the_rest(self):
        rows = ROWS[:2] + [row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL", unsure=True)]
        home, _, out, _ = self.read(PHOTO, rows=rows)
        self.assertEqual((out["saved"], out["waiting"]), (2, 1))


if __name__ == "__main__":
    unittest.main()
