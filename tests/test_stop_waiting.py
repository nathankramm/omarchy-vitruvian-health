"""Round 35, F-2 (= R24-F9, R30-F-4's class): with an agent Vitruvian can't watch (Codex, Gemini: their prompt isn't on
their command line), a closed terminal locked Add for 10 minutes and the plan for 15, behind a line that said the
agent "is reading". The line now says Vitruvian waits, and Stop waiting is there at once: it ends the wait, refuses
that agent's late answer and takes a zip's opened files away. A watched agent (Claude) is unchanged. Every file is
synthetic."""

import json
import os
import unittest

import helpers
from test_any_zip import PDF, make, scratch_folders
from test_zip_skips import home

CODEX = {"VITRUVIAN_AGENT_FILE": os.path.join(helpers.FIXTURES, "agent-codex")}


def card(h, env=CODEX):
    return helpers.run(h, "card", env=env)[0]


class AddTest(unittest.TestCase):
    def setUp(self):
        self.h = home()
        out, code = helpers.run(self.h, "add", make("labs.zip", {"lab.pdf": PDF}), env=CODEX)
        self.assertEqual(code, 0, out)
        self.rid = out["request_id"]

    def test_the_line_says_it_waits_with_the_way_out(self):
        line = card(self.h)["activity"]
        self.assertEqual(line["text"], "Waiting for Codex's answer about labs.zip")
        self.assertEqual((line["link"], line["action"]), ("Stop waiting ›", "add-stop"))
        self.assertNotIn("is reading", line["text"])

    def test_stop_ends_the_wait_and_refuses_a_late_answer(self):
        out, code = helpers.run(self.h, "add-stop", env=CODEX)
        self.assertEqual((code, out["stopped"]), (0, True), out)
        c = card(self.h)
        self.assertFalse(c["waiting"]["add"])
        self.assertEqual(c["activity"]["action"], "")
        self.assertEqual(scratch_folders(self.h), [])
        late = {"format": 1, "request_id": self.rid, "document": {"kind": "lab report"}, "rows": [], "notes": ""}
        with open(os.path.join(self.h, "proposal.json"), "w", encoding="utf-8") as f:
            json.dump(late, f)
        out, code = helpers.run(self.h, "proposal-check", env=CODEX, check=False)
        self.assertEqual(code, 1, out)
        out, code = helpers.run(self.h, "add-text", "LDL 104 mg/dL", env=CODEX)
        self.assertEqual(code, 0, out)

    def test_a_watched_agent_keeps_its_line(self):
        h = home()
        out, code = helpers.run(h, "add-text", "LDL 104 mg/dL")
        self.assertEqual(code, 0, out)
        line = card(h, env=None)["activity"]
        self.assertIn("is reading your typed note", line["text"])
        self.assertEqual(line["action"], "")


class PlanTest(unittest.TestCase):
    def test_an_unwatched_plan_offers_the_way_out_at_once(self):
        from test_coach import HOME_GYM, coach_home, profile_save

        h = coach_home()
        profile_save(h, HOME_GYM)
        out, code = helpers.run(h, "coach", env=CODEX)
        self.assertEqual(code, 0, out)
        c = card(h)
        self.assertEqual(c["plan"]["coach"]["action"], "reset", c["plan"]["coach"])
        self.assertIn("can't see Codex's terminal", c["plan"]["coach"]["reason"])
        self.assertEqual((c["activity"]["text"], c["activity"]["action"]), ("Waiting for Codex's plan", "coach-reset"))


if __name__ == "__main__":
    unittest.main()
