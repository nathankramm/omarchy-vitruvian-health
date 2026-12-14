"""A notice about one import or document ends on its own (round 72, D550): "Added 132 values from your Nov 11 WHOOP
export · Undo · Dismiss" stayed until dismissed, a month later too. Each now ends a week after its event, or at the next
import or document, whichever is first; the document's Records line keeps Remove."""

import json
import os
import tempfile
import time
import unittest

import helpers
import scenarios
from test_health_files import apple_export
from test_seamless import sample

PID = "01SAMPLEPROPOSAL0000000000"
# a week, said here, not read from the code under test
WEEK = 7 * 24 * 60 * 60
# helpers.run pins the day; the card's now is its noon, Chicago time
TODAY = "2026-10-30"


def with_banner(at):
    data = sample("--today", TODAY)
    write(data, "intake.json", {"proposal": PID, "at": at})
    return data


def write(home, name, value):
    with open(os.path.join(home, name), "w", encoding="utf-8") as f:
        json.dump(value, f)


def age(home, name, seconds):
    then = time.time() - seconds
    os.utime(os.path.join(home, name), (then, then))


def card(home):
    out, code = helpers.run(home, "card", today=TODAY)
    assert code == 0, out
    return out


def an_export():
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "export.zip")
    apple_export(path)
    return path


class BannerTest(unittest.TestCase):
    def test_six_days_on_the_banner_still_says_what_was_added(self):
        intake = card(with_banner("2026-10-24T12:30:00-05:00"))["intake"]
        self.assertIsNotNone(intake)
        self.assertTrue(intake["text"].startswith("Added "), intake)
        self.assertEqual(intake["undo"], "Undo")

    def test_a_week_and_an_hour_on_it_has_ended(self):
        self.assertIsNone(card(with_banner("2026-10-23T11:00:00-05:00"))["intake"])

    def test_its_document_keeps_remove_on_its_records_line(self):
        out = card(with_banner("2026-10-01T09:00:00-05:00"))
        self.assertIsNone(out["intake"])
        lines = [line for g in out["records"]["groups"] for line in g.get("lines", []) if line.get("proposal") == PID]
        self.assertTrue(lines, out["records"]["groups"])
        self.assertTrue(all(line.get("remove") for line in lines), lines)

    def test_the_next_import_ends_it(self):
        data = with_banner("2026-10-30T11:00:00-05:00")
        self.assertIsNotNone(card(data)["intake"])
        out, code = helpers.run(data, "import-apple-health", an_export(), today=TODAY)
        self.assertEqual(code, 0, out)
        self.assertIsNone(card(data)["intake"])
        self.assertFalse(os.path.exists(os.path.join(data, "intake.json")))


class JobNoticeTest(unittest.TestCase):
    """The line a quiet job leaves: an Add the agent never answered, a read the local model ended, a failed import."""

    def unanswered_home(self, seconds):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        age(home, "request.json", seconds)
        return home

    def failed_home(self, seconds):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        write(home, "status.json", {"state": "failed", "message": "This file is not an Apple Health export."})
        age(home, "status.json", seconds)
        return home

    def test_an_unanswered_add_is_said_for_a_week(self):
        notice = card(self.unanswered_home(WEEK - 3600))["job_notice"]
        self.assertTrue(notice.startswith("Your agent didn't answer about "), notice)

    def test_an_unanswered_add_a_week_and_an_hour_on_is_not(self):
        self.assertEqual(card(self.unanswered_home(WEEK + 3600))["job_notice"], "")

    def test_an_unanswered_add_ends_at_the_next_import(self):
        home = self.unanswered_home(3600)
        write(home, "status.json", {"state": "done", "message": "Imported", "name": "export.zip"})
        self.assertEqual(card(home)["job_notice"], "")

    def test_a_read_the_local_model_ended_a_week_on_is_not_said(self):
        home = self.unanswered_home(0)
        with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
            req = json.load(f)
        ended = "The local model stopped reading: this computer ran short of memory."
        write(home, "request.json", {**req, "kind": "add-stopped", "ended": ended})
        age(home, "request.json", 3600)
        self.assertEqual(card(home)["job_notice"], ended)
        age(home, "request.json", WEEK + 3600)
        self.assertEqual(card(home)["job_notice"], "")

    def test_a_failed_import_is_said_for_a_week(self):
        self.assertEqual(card(self.failed_home(3600))["job_notice"], "This file is not an Apple Health export.")
        self.assertEqual(card(self.failed_home(WEEK + 3600))["job_notice"], "")

    def test_a_failed_import_ends_at_the_next_document(self):
        home = self.failed_home(2 * 3600)
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        write(home, "proposal.json", {"rows": []})
        age(home, "request.json", 3600)
        self.assertEqual(card(home)["job_notice"], "")


if __name__ == "__main__":
    unittest.main()
