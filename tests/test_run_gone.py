"""Nobody waits on a closed terminal (round 23): a run Vitruvian started whose process is gone ends its wait in about a
minute, and a run that is alive but slow keeps the waits it had.

Live, 2026-11-11: the owner closed Claude's terminal with no plan back, and Make a plan and Rewrite plan stayed dim for
15 minutes. The signal is the agent's own command line: Omarchy hands the prompt, which carries the request's id, to
the terminal and the agent as an argument, and both live exactly as long as the window."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import helpers
import scenarios
from test_coach import HOME_GYM, coach_home, profile_save, read, run_coach
from vitruvian import cli, jobs, runs, verbs_coach
from vitruvian.store import Store

RUNNING = "Claude is writing your plan in a terminal window; the plan shows here once it passes Vitruvian's check."
GONE = "Claude's terminal window closed before your plan came back."


def age(home, name, seconds):
    then = time.time() - seconds
    os.utime(os.path.join(home, name), (then, then))


class StandIn:
    """A process of this user carrying `marker` in its command line, as an agent's terminal carries its prompt."""

    def __init__(self, test, *marker):
        self.proc = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(600)", *marker])
        test.addCleanup(self.stop)
        # until its exec, a child's command line is its parent's
        if not helpers.wait_for(lambda: helpers.carries(self.proc.pid, marker[-1].encode())):
            raise AssertionError("the stand-in never started")

    def stop(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()


def unnamed(home, name="request.json"):
    """A job an earlier version started: it didn't note which agent it opened (before round 74)."""
    path = os.path.join(home, name)
    stat = os.stat(path)
    with open(path, encoding="utf-8") as f:
        job = json.load(f)
    del job["agent"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))


def coach_of(home, **kw):
    card, _ = helpers.run(home, "card", **kw)
    return card["coach"], card["waiting"]["coach"]


def asked_home():
    home = coach_home()
    run_coach(home)
    return home


class CoachTest(unittest.TestCase):
    def test_the_prompt_carries_the_request(self):
        home = coach_home()
        out, _ = run_coach(home)
        rid = read(home, "request.json")["request_id"]
        self.assertIn(rid, out["command"][-1])
        self.assertTrue(read(home, "request.json")["watch"])

    def test_a_closed_terminal_offers_the_way_out_within_a_minute(self):
        home = asked_home()
        age(home, "request.json", runs.GONE_SECONDS + 5)
        block, waiting = coach_of(home)
        self.assertEqual(block["reason"], GONE)
        self.assertEqual(
            (block["link"], block["action"], block["enabled"]), ("Stop waiting for this plan", "reset", False)
        )
        # the window stops asking: nothing is coming
        self.assertFalse(waiting)

    def test_the_first_minute_waits_for_the_terminal_to_open(self):
        home = asked_home()
        age(home, "request.json", runs.GONE_SECONDS - 10)
        block, waiting = coach_of(home)
        self.assertEqual((block["reason"], block["link"], waiting), (RUNNING, "", True))

    def test_a_run_alive_but_slow_keeps_waiting(self):
        home = asked_home()
        StandIn(self, "--prompt", "Read the brief. " + read(home, "request.json")["request_id"])
        age(home, "request.json", 5 * 60)
        block, waiting = coach_of(home)
        self.assertEqual((block["reason"], block["link"], waiting), (RUNNING, "", True))

    def test_alive_past_15_minutes_it_says_how_long(self):
        home = asked_home()
        StandIn(self, read(home, "request.json")["request_id"])
        age(home, "request.json", 20 * 60)
        block, waiting = coach_of(home)
        self.assertEqual(
            block["reason"], "Claude started your plan 20 minutes ago in a terminal window, and nothing has come back."
        )
        self.assertEqual((block["link"], waiting), ("Stop waiting for this plan", True))

    def test_another_requests_process_is_not_this_ones(self):
        home = asked_home()
        StandIn(self, "01JAAAAAAAAAAAAAAAAAAAAAAA")
        age(home, "request.json", runs.GONE_SECONDS + 5)
        self.assertEqual(coach_of(home)[0]["reason"], GONE)

    def test_a_request_that_cannot_be_watched_waits_as_before(self):
        """An agent handed its prompt on the clipboard has no command line to read, and nor has a request from before
        round 23."""
        home = asked_home()
        req = read(home, "request.json")
        del req["watch"]
        with open(os.path.join(home, "request.json"), "w", encoding="utf-8") as f:
            json.dump(req, f)
        age(home, "request.json", 5 * 60)
        block, waiting = coach_of(home)
        self.assertEqual((block["reason"], block["link"], waiting), (RUNNING, "", True))

    def test_an_agent_with_the_prompt_on_the_clipboard_is_not_watched(self):
        home = coach_home()
        agent = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
        with open(agent, "w", encoding="utf-8") as f:
            f.write("freebuff\n")
        profile_save(home, HOME_GYM)
        out, code = helpers.run(home, "coach", env={"VITRUVIAN_AGENT_FILE": agent})
        self.assertEqual(code, 0, out)
        self.assertFalse(read(home, "request.json").get("watch"))

    def test_stop_waiting_opens_make_a_plan(self):
        home = asked_home()
        age(home, "request.json", runs.GONE_SECONDS + 5)
        helpers.run(home, "coach-reset")
        block, waiting = coach_of(home)
        self.assertEqual((block["enabled"], block["reason"], block["link"], waiting), (True, "", "", False))

    def test_with_no_agent_name_it_says_your_agent(self):
        home = asked_home()
        unnamed(home)
        age(home, "request.json", runs.GONE_SECONDS + 5)
        block, _ = coach_of(home, env={"VITRUVIAN_AGENT_FILE": "/nonexistent/agent"})
        self.assertEqual(block["reason"], "Your agent's terminal window closed before your plan came back.")


class AddTest(unittest.TestCase):
    def added(self):
        home = asked_home()
        os.remove(os.path.join(home, "request.json"))
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        return home, read(home, "request.json")

    def test_the_prompt_carries_the_request(self):
        home = asked_home()
        os.remove(os.path.join(home, "request.json"))
        out, _ = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertIn(out["request_id"], out["command"][-1])

    def test_a_closed_terminal_says_so_within_a_minute(self):
        home, req = self.added()
        age(home, "request.json", runs.GONE_SECONDS + 5)
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["waiting"]["add"])
        name = helpers.request_name(home)
        self.assertEqual(card["job_notice"], f"Your agent didn't answer about {name}. Add it again.")
        # and a plan may start
        self.assertEqual(helpers.run(home, "coach")[1], 0)

    def test_alive_it_keeps_waiting(self):
        home, req = self.added()
        StandIn(self, req["request_id"])
        age(home, "request.json", 5 * 60)
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["waiting"]["add"])
        self.assertEqual(card["job_notice"], "")
        self.assertEqual(helpers.run(home, "coach")[0]["error"], verbs_coach.DOCUMENT_FIRST)


class AgentTestTest(unittest.TestCase):
    def started(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "agent-test")
        self.assertEqual(code, 0, out)
        return home, out

    def test_the_prompt_carries_the_request(self):
        home, out = self.started()
        self.assertIn(read(home, "agent-test.json")["request_id"], out["command"][-1])

    def test_a_closed_terminal_fails_within_a_minute(self):
        home, _ = self.started()
        age(home, "agent-test.json", runs.GONE_SECONDS + 5)
        self.assertEqual(helpers.run(home, "agent-test", "status")[0]["state"], "failed")

    def test_alive_it_keeps_waiting(self):
        home, _ = self.started()
        StandIn(self, read(home, "agent-test.json")["request_id"])
        age(home, "agent-test.json", 5 * 60)
        self.assertEqual(helpers.run(home, "agent-test", "status")[0]["state"], "waiting")


class ImportTest(unittest.TestCase):
    def status_home(self, status, seconds=5):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "status.json"), "w", encoding="utf-8") as f:
            json.dump(status, f)
        age(home, "status.json", seconds)
        return home

    def dead_pid(self):
        proc = subprocess.Popen([sys.executable, "-I", "-c", "pass", "import-apple-health"])
        proc.wait()
        return proc.pid

    def test_an_import_whose_process_ended_reads_as_stopped_at_once(self):
        status = {"state": "running", "message": "Importing", "pid": self.dead_pid(), "verb": "import-apple-health"}
        card, _ = helpers.run(self.status_home(status), "card")
        self.assertEqual(card["import"], {"state": "failed", "message": jobs.IMPORT_STOPPED})
        self.assertFalse(card["waiting"]["import"])

    def test_a_live_import_stays_running(self):
        proc = StandIn(self, "import-apple-health").proc
        status = {"state": "running", "message": "Importing", "pid": proc.pid, "verb": "import-apple-health"}
        card, _ = helpers.run(self.status_home(status, 5 * 60), "card")
        self.assertEqual(card["import"], {"state": "running", "message": "Importing"})
        self.assertTrue(card["waiting"]["import"])

    def test_another_program_on_the_same_pid_is_not_the_import(self):
        proc = StandIn(self, "something-else").proc
        status = {"state": "running", "message": "Importing", "pid": proc.pid, "verb": "import-apple-health"}
        card, _ = helpers.run(self.status_home(status), "card")
        self.assertEqual(card["import"]["state"], "failed")

    def test_an_import_that_never_started_reads_as_stopped_after_a_minute(self):
        card, _ = helpers.run(self.status_home({"state": "starting", "message": "Starting the import"}, 65), "card")
        self.assertEqual(card["import"]["state"], "failed")

    def test_a_starting_import_gets_its_minute(self):
        card, _ = helpers.run(self.status_home({"state": "starting", "message": "Starting the import"}, 20), "card")
        self.assertEqual(card["import"]["state"], "starting")

    def test_the_import_writes_its_own_process(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        zip_path = os.path.join(helpers.FIXTURES, "sample", "downloads", "export.zip")
        seen = []
        orig = Store.write_json

        def spy(store, name, obj, **kw):
            if name == "status.json":
                seen.append(dict(obj))
            return orig(store, name, obj, **kw)

        with (
            mock.patch.object(Store, "write_json", spy),
            mock.patch.dict(os.environ, {"VITRUVIAN_TODAY": "2026-10-30"}),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            cli.main(["--data", home, "import-apple-health", zip_path])
        running = [s for s in seen if s.get("state") == "running"]
        self.assertTrue(running)
        self.assertEqual({(s.get("pid"), s.get("verb")) for s in running}, {(os.getpid(), "import-apple-health")})


class ReadTest(unittest.TestCase):
    def test_no_process_table_tells_nothing(self):
        old = runs.PROC
        runs.PROC = os.path.join(helpers.new_home(), "no-proc")
        try:
            self.assertIsNone(runs.carried("x"))
            self.assertIsNone(runs.running(os.getpid(), "x"))
        finally:
            runs.PROC = old

    def test_a_live_process_is_found_and_a_gone_one_is_not(self):
        marker = "01JZZZZZZZZZZZZZZZZZZZZZZZ"
        standin = StandIn(self, marker)
        self.assertTrue(runs.carried(marker))
        self.assertTrue(runs.running(standin.proc.pid, marker))
        standin.stop()
        self.assertFalse(runs.carried(marker))
        self.assertFalse(runs.running(standin.proc.pid, marker))

    def test_another_users_process_does_not_count(self):
        marker = "01JYYYYYYYYYYYYYYYYYYYYYYY"
        standin = StandIn(self, marker)
        with mock.patch.object(runs.os, "getuid", return_value=os.getuid() + 1):
            self.assertFalse(runs.carried(marker))
            self.assertFalse(runs.running(standin.proc.pid, marker))

    def test_the_reading_process_does_not_count_itself(self):
        marker = "01JXXXXXXXXXXXXXXXXXXXXXXX"
        standin = StandIn(self, marker)
        with mock.patch.object(runs.os, "getpid", return_value=standin.proc.pid):
            self.assertFalse(runs.carried(marker))

    def test_where_nothing_can_be_told_nothing_is_gone(self):
        req = {"request_id": "01JWWWWWWWWWWWWWWWWWWWWWWW", "watch": True}
        self.assertTrue(jobs.gone(req, runs.GONE_SECONDS + 5))
        with mock.patch.object(runs, "PROC", os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "none")):
            self.assertFalse(jobs.gone(req, runs.GONE_SECONDS + 5))

    def test_a_coach_request_reads_its_own_store(self):
        home = asked_home()
        self.assertFalse(jobs.coach_gone(Store(home)))


if __name__ == "__main__":
    unittest.main()
