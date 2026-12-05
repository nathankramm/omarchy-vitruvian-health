"""Round 57, R54-3: Add's rules that no test failed on when they were gone. A fix from an agent's own run, the name a
running import shows, a refused Add's copy, a late answer after Stop waiting, and a zip's scratch copy. Every document
and value is synthetic."""

import json
import os
import subprocess
import tempfile
import time
import unittest
import uuid
import zipfile

import helpers
import scenarios
from test_add import LIPIDS, start_add, write_proposal
from test_import_stop import ENGINE, _env, long_export
from test_import_stop_heard import going
from vitruvian import unzip, verbs_add

BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
MARK = "Vitruvian request 01TESTREQUEST. Read the brief."


def dropped(name, data):
    path = os.path.join(tempfile.mkdtemp(prefix="drops-", dir=os.environ["VITRUVIAN_HOME"]), name)
    with open(path, "wb") as f:
        f.write(data)
    return path


def read(home, name):
    with open(os.path.join(home, name), encoding="utf-8") as f:
        return json.load(f)


def docs(home):
    folder = os.path.join(home, "docs")
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


class AgentFixTest(unittest.TestCase):
    """Round 35, D2-5: a fix is the person's, as Confirm is. From a shell whose parent carries an agent's prompt, and
    with the right number of arguments, fix-row is refused and nothing is written."""

    def fix_under(self, marker):
        home, rid = start_add()
        write_proposal(home, rid, LIPIDS)
        # bash stays the parent, carrying the marker as its own argument, never the engine's
        script = '"$0" fix-row "$1" 1 104 mg/dL; rc=$?; : done; exit $rc'
        proc = subprocess.run(
            ["bash", "-c", script, BIN, rid, marker], capture_output=True, text=True, env=helpers.engine_env(home)
        )
        return home, json.loads(proc.stdout), proc.returncode

    def test_an_agents_run_never_fixes_a_row(self):
        home, out, code = self.fix_under(MARK)
        self.assertEqual((code, out.get("ok")), (1, False), out)
        self.assertEqual(out.get("error"), verbs_add.WINDOW_ONLY)
        self.assertFalse(os.path.exists(os.path.join(home, "fixes.json")))

    def test_the_window_fixes_it(self):
        _, out, code = self.fix_under("quickshell")
        self.assertEqual((code, out.get("ok")), (0, True), out)


class ImportNameTest(unittest.TestCase):
    """While an import reads, its status names the file, and the window's line says it: "Importing <file> · n%"."""

    def test_a_running_import_names_its_file(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(os.path.dirname(long_export()), "my-health-export.zip")
        os.rename(os.path.join(os.path.dirname(path), "export.zip"), path)
        job = subprocess.Popen([ENGINE, "import-apple-health", path], env=_env(home), stdout=subprocess.DEVNULL)
        self.addCleanup(job.wait)
        self.addCleanup(job.kill)
        self.assertTrue(going(home), "the import never got going")
        status = read(home, "status.json")
        card, _ = helpers.run(home, "card")
        helpers.run(home, "import-stop")
        self.assertEqual(status.get("name"), "my-health-export.zip", status)
        self.assertTrue(card["activity"]["text"].startswith("Importing my-health-export.zip"), card["activity"])


class SecondAddTest(unittest.TestCase):
    """Round 28, review #1, and round 35, D1-3: while an agent reads one document, a second Add is refused, and the
    refused document leaves no copy of itself in the record."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        out, code = helpers.run(self.home, "add", dropped("ldl-report.pdf", b"%PDF-1.4\n% synthetic LDL report\n"))
        self.assertEqual(code, 0, out)
        self.before = docs(self.home)

    def test_a_refused_file_keeps_no_copy(self):
        out, code = helpers.run(self.home, "add", dropped("hdl-report.pdf", b"%PDF-1.4\n% synthetic HDL report\n"))
        self.assertEqual(code, 1, out)
        self.assertEqual(docs(self.home), self.before)

    def test_a_refused_typed_note_keeps_no_copy(self):
        out, code = helpers.run(self.home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 1, out)
        self.assertEqual(docs(self.home), self.before)


class StoppedAddTest(unittest.TestCase):
    """Round 35, F-2: once the person stopped waiting, the agent's answer saves nothing, whether or not its check names
    the request, and its file goes."""

    def test_a_late_answer_with_no_request_named(self):
        home, rid = start_add()
        out, code = helpers.run(home, "add-stop")
        self.assertTrue(out.get("stopped"), out)
        write_proposal(home, rid, LIPIDS)
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual((code, out.get("error")), (1, verbs_add.LATE), out)
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            self.assertEqual([e for e in map(json.loads, f) if e.get("proposal") == rid], [])


class ScratchTest(unittest.TestCase):
    """A job's own folder goes when the next Add starts (round 35, D1-3; round 38, M20), and a zip's copy stays while
    its agent still fixes a proposal that failed the check (round 28, review #22)."""

    def test_the_last_jobs_folder_goes_with_the_next_add(self):
        """The one job folder is emptied for every job anyway; a job that started while another's terminal was open in
        it (Test it) got a folder of its own, and only the next Add takes that one away."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        tested = f"01R57BTEST{uuid.uuid4().hex[:12].upper()}"
        terminal = subprocess.Popen(["bash", "-c", "sleep 60; true", tested])
        self.addCleanup(terminal.wait)
        self.addCleanup(terminal.kill)
        self.assertTrue(helpers.wait_for(lambda: helpers.carries(terminal.pid, tested.encode())))
        with open(os.path.join(home, "agent-test.json"), "w", encoding="utf-8") as f:
            json.dump({"request_id": tested, "workspace": os.path.join(home, "unpacked", unzip.AGENT_FOLDER)}, f)
        out, code = helpers.run(home, "add", dropped("ldl-report.pdf", b"%PDF-1.4\n% synthetic LDL report\n"))
        self.assertEqual(code, 0, out)
        first = read(home, "request.json")["workspace"]
        self.assertNotEqual(os.path.basename(first), unzip.AGENT_FOLDER)
        self.assertTrue(os.path.isdir(first))
        terminal.kill()
        terminal.wait()
        # the first agent never answered: ten minutes on, the next Add goes
        then = time.time() - 11 * 60
        os.utime(os.path.join(home, "request.json"), (then, then))
        out, code = helpers.run(home, "add", dropped("hdl-report.pdf", b"%PDF-1.4\n% synthetic HDL report\n"))
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(first), "the first job's folder stayed after the next Add")

    def test_a_zips_copy_stays_while_its_check_fails(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        path = dropped("labs.zip", b"")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("hdl.pdf", b"%PDF-1.4\n% synthetic HDL report\n")
        out, code = helpers.run(home, "add", path)
        self.assertEqual(code, 0, out)
        request = read(home, "request.json")
        unpacked = request["unpacked"]
        self.assertTrue(os.path.isdir(unpacked))
        # the agent's first try fails the check: it fixes it from the same files
        write_proposal(home, request["request_id"], LIPIDS, format=2)
        out, code = helpers.run(home, "proposal-check")
        self.assertEqual(code, 1, out)
        helpers.run(home, "card")
        self.assertTrue(os.path.isdir(unpacked), "the zip's copy went while its agent was still fixing its answer")


if __name__ == "__main__":
    unittest.main()
