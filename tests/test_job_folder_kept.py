"""Round 40, M18 (D1-6, D2-1): the folder an agent works in was swept 15 minutes into its job, while the card still said
"Claude is writing your plan": a late plan, or a rewrite asked in the open terminal, could no longer run plan-check
there. A job's own folder stays until the job ends and the next job takes it. Every value is synthetic."""

import json
import os
import tempfile
import time
import unittest

import helpers
from test_any_zip import PDF, make, scratch_folders
from test_lean import the_sample
from test_stop_waiting import CODEX
from test_zip_skips import home


def aged(path, minutes):
    old = time.time() - minutes * 60
    os.utime(path, (old, old))


# a weight the change check asks about, with the person's answer for exactly it
W230 = {
    "values": {"weight": {"readings": ["230"], "unit": "lb"}},
    "confirm": helpers.answers({"weight": {"readings": ["230"], "unit": "lb"}}, ["weight"]),
}


class JobFolderKeptTest(unittest.TestCase):
    def test_a_plans_folder_outlives_the_sweep(self):
        home = the_sample()
        helpers.run(home, "checkin-save", json.dumps(W230))
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        folder = out["cwd"]
        self.assertTrue(os.path.isdir(folder), out)
        aged(folder, 16)
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["waiting"]["coach"], card["waiting"])
        self.assertTrue(os.path.isdir(folder))

    def test_an_adds_folder_outlives_the_sweep(self):
        home = the_sample()
        path = os.path.join(home, "labs.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("LDL 104 mg/dL 2026-10-20\n")
        out, code = helpers.run(home, "add", path)
        self.assertEqual(code, 0, out)
        folder = out["cwd"]
        aged(folder, 16)
        helpers.run(home, "card")
        self.assertTrue(os.path.isdir(folder))

    def test_a_folder_no_job_names_still_goes(self):
        home = the_sample()
        os.makedirs(os.path.join(home, "unpacked"), mode=0o700)
        stray = tempfile.mkdtemp(prefix="zip-", dir=os.path.join(home, "unpacked"))
        aged(stray, 16)
        helpers.run(home, "card")
        self.assertFalse(os.path.exists(stray))


class UnwatchedEndsTest(unittest.TestCase):
    """Round 40, D1-5 (R30-M15): with an agent Vitruvian can't watch that never answered, a zip's unpacked copy stayed
    for good, and Stop waiting did nothing once the 10 minutes were over. The job ends a day after the Add now, and
    Stop waiting ends it at any time before."""

    def setUp(self):
        self.h = home()
        out, code = helpers.run(self.h, "add", make("labs.zip", {"lab.pdf": PDF}), env=CODEX)
        self.assertEqual(code, 0, out)
        (self.folder,) = scratch_folders(self.h)

    def age(self, minutes):
        aged(os.path.join(self.h, "request.json"), minutes)
        aged(os.path.join(self.h, "unpacked", self.folder), minutes)

    def test_a_day_with_no_answer_ends_it(self):
        self.age(23 * 60)
        helpers.run(self.h, "card", env=CODEX)
        self.assertEqual(scratch_folders(self.h), [self.folder])
        self.age(24 * 60 + 1)
        helpers.run(self.h, "card", env=CODEX)
        self.assertEqual(scratch_folders(self.h), [])

    def test_stop_waiting_after_ten_minutes(self):
        self.age(11)
        out, code = helpers.run(self.h, "add-stop", env=CODEX)
        self.assertEqual((code, out["stopped"]), (0, True), out)
        self.assertEqual(scratch_folders(self.h), [])


class OneJobFolderTest(unittest.TestCase):
    """Round 40's open question: Claude Code asks "Do you trust this folder?" in a folder it hasn't been trusted in,
    and remembers the answer by the folder's path (code.claude.com/docs/en/security), and every job started in a new
    folder, so every Add and plan stopped on the question. Every job starts in one folder now, emptied for it; a job
    whose last agent may still be there gets a folder of its own."""

    def test_an_add_and_a_plan_start_in_the_same_folder(self):
        home = the_sample()
        path = os.path.join(home, "labs.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("LDL 104 mg/dL 2026-10-20\n")
        add, code = helpers.run(home, "add", path)
        self.assertEqual(code, 0, add)
        helpers.run(home, "add-stop")
        helpers.run(home, "discard", add["request_id"])
        helpers.run(home, "checkin-save", json.dumps(W230))
        plan, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, plan)
        self.assertEqual(os.path.basename(add["cwd"]), "zip-agentjob")
        self.assertEqual(plan["cwd"], add["cwd"])


if __name__ == "__main__":
    unittest.main()
