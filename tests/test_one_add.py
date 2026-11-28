"""One Add at a time (round 28, review #1): while an agent reads one document, every other Add, drop and add-many is
refused beside its control, and a proposal from an Add the window stopped waiting for is never saved under the next.
Every document is synthetic."""

import json
import os
import tempfile
import time
import unittest
import zipfile

import helpers
import scenarios

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="drops-", dir=os.environ["VITRUVIAN_HOME"])


def dropped(name, data=PDF):
    path = os.path.join(folder(), name)
    with open(path, "wb") as f:
        f.write(data)
    return path


def request(home):
    with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
        return json.load(f)


def proposal(rid, sha, metric="ldl_c", value="104"):
    row = {
        "row": 1,
        "page": 1,
        "metric": metric,
        "label_as_written": metric,
        "value_as_written": value,
        "unit_as_written": "mg/dL",
        "date_as_written": "2026-10-02",
        "lab_range_as_written": None,
    }
    return {"format": 1, "request_id": rid, "document": {"sha256": sha, "kind": "lab report"}, "rows": [row]}


def write_proposal(home, body):
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(body, f)


def saved(home, metric):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("metric") == metric]


class OneAddTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        out, code = helpers.run(self.home, "add", dropped("ldl-report.pdf"))
        self.assertEqual(code, 0, out)
        self.first = request(self.home)

    def assert_refused(self, out, code):
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], "Your agent is still reading ldl-report.pdf. Add this when it finishes.")
        self.assertEqual(request(self.home)["request_id"], self.first["request_id"])

    def test_a_second_file_waits(self):
        self.assert_refused(*helpers.run(self.home, "add", dropped("hdl-report.pdf")))

    def test_a_typed_note_waits(self):
        self.assert_refused(*helpers.run(self.home, "add-text", "BP 128/82 this morning"))

    def test_a_zip_waits_and_leaves_nothing(self):
        path = os.path.join(folder(), "labs.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("hdl.pdf", PDF)
        unpacked = os.path.join(self.home, "unpacked")
        before = sorted(os.listdir(unpacked)) if os.path.isdir(unpacked) else []
        self.assert_refused(*helpers.run(self.home, "add", path))
        # the running job's own workspace stays (round 38, M20); the refused zip adds nothing beside it
        self.assertEqual(sorted(os.listdir(unpacked)) if os.path.isdir(unpacked) else [], before)

    def test_several_dropped_files_wait(self):
        out, code = helpers.run(self.home, "add-many", dropped("hdl.pdf"), dropped("tsh.pdf"))
        self.assertEqual(code, 1, out)
        self.assertIn("Your agent is still reading ldl-report.pdf", out["error"])
        self.assertEqual(request(self.home)["request_id"], self.first["request_id"])

    def test_a_new_add_goes_once_the_first_is_answered(self):
        write_proposal(self.home, proposal(self.first["request_id"], self.first["document"]["sha256"]))
        out, code = helpers.run(self.home, "proposal-check", "--request", self.first["request_id"])
        self.assertEqual(code, 0, out)
        out, code = helpers.run(self.home, "add", dropped("hdl-report.pdf"))
        self.assertEqual(code, 0, out)


class LateAnswerTest(unittest.TestCase):
    """The window stopped waiting after 10 minutes and a second Add went: the first agent's late proposal, whichever id
    it copies, is never saved under the second document."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        helpers.run(self.home, "add", dropped("ldl-report.pdf"))
        self.first = request(self.home)
        then = time.time() - 11 * 60
        os.utime(os.path.join(self.home, "request.json"), (then, then))
        out, code = helpers.run(self.home, "add", dropped("hdl-report.pdf"))
        self.assertEqual(code, 0, out)
        self.prompt = out["command"][-1]
        self.second = request(self.home)

    def test_the_prompt_names_its_own_request(self):
        self.assertIn(f"proposal-check --request {self.second['request_id']}`", self.prompt)

    def test_the_late_agent_copying_the_new_id_saves_nothing(self):
        write_proposal(self.home, proposal(self.second["request_id"], self.second["document"]["sha256"]))
        out, code = helpers.run(self.home, "proposal-check", "--request", self.first["request_id"])
        self.assertEqual(code, 1, out)
        self.assertIn("Vitruvian stopped waiting for it", out["error"])
        self.assertEqual(saved(self.home, "ldl_c"), [])
        # its file is gone, so the second document's Review never shows the first's values
        self.assertFalse(os.path.exists(os.path.join(self.home, "proposal.json")))

    def test_the_late_agent_with_its_own_id_saves_nothing(self):
        write_proposal(self.home, proposal(self.first["request_id"], self.first["document"]["sha256"]))
        out, code = helpers.run(self.home, "proposal-check", "--request", self.first["request_id"])
        self.assertEqual(code, 1, out)
        self.assertEqual(saved(self.home, "ldl_c"), [])

    def test_the_second_agent_still_saves(self):
        write_proposal(self.home, proposal(self.second["request_id"], self.second["document"]["sha256"], "hdl_c", "55"))
        out, code = helpers.run(self.home, "proposal-check", "--request", self.second["request_id"])
        self.assertEqual(code, 0, out)
        self.assertEqual([e["value"] for e in saved(self.home, "hdl_c")], [55.0])


if __name__ == "__main__":
    unittest.main()
