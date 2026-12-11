"""Two jobs never overlap, a stuck plan has a way out, and a job that went quiet says so (U8–U10)."""

import json
import os
import time
import unittest
from unittest import mock

import helpers
import scenarios
from test_coach import check, coach_home, read, run_coach, text_of, valid_plan
from test_run_gone import StandIn
from vitruvian import jobs, launch, verbs_add, verbs_coach, views_plan
from vitruvian.store import Store

AGENT = os.path.join(helpers.FIXTURES, "agent-claude")

RUNNING = "Claude is writing your plan in a terminal window; the plan shows here once it passes Vitruvian's check."


def age(home, name, seconds):
    then = time.time() - seconds
    os.utime(os.path.join(home, name), (then, then))


def ready_home():
    home = coach_home()
    run_coach(home)
    return home


def added_home():
    """An Add sent to the agent: the request is out, no proposal yet."""
    home = ready_home()
    os.remove(os.path.join(home, "request.json"))
    out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
    assert code == 0, out
    return home


def coach_of(home, **kw):
    card, _ = helpers.run(home, "card", **kw)
    return card["coach"]


def write_plan(home):
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        f.write("{}")


class NoOverlapTest(unittest.TestCase):
    """U8: an Add during a plan, or a plan during an Add, used to end the other (M-101, M-102)."""

    def test_a_plan_waits_for_the_document(self):
        home = added_home()
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out.get("error")), (1, verbs_coach.DOCUMENT_FIRST))
        self.assertEqual(coach_of(home)["reason"], "Wait for your agent to finish the document first.")
        self.assertFalse(coach_of(home)["enabled"])

    def test_a_document_waits_for_the_plan(self):
        home = ready_home()
        for args in (("add-text", "BP 128/82"),):
            out, code = helpers.run(home, *args)
            self.assertEqual((code, out.get("error")), (1, verbs_add.PLAN_FIRST))
        self.assertEqual(verbs_add.PLAN_FIRST, "Wait for your agent to finish your plan first.")

    def test_each_runs_once_the_other_is_done(self):
        home = added_home()
        age(home, "request.json", jobs.ADD_WAIT_SECONDS + 5)
        self.assertEqual(helpers.run(home, "coach")[1], 0)


class StuckPlanTest(unittest.TestCase):
    """U9: a crash or a closed terminal read "A plan is being made…" for 2 hours (M-104)."""

    def test_a_plan_on_its_way_says_only_that(self):
        """D187: one status line, naming the agent and pointing at its terminal window."""
        block = coach_of(ready_home())
        self.assertEqual((block["reason"], block["link"]), (RUNNING, ""))

    def test_no_plan_yet_waits_while_a_plan_is_on_its_way(self):
        """D187: "No plan yet. Make a plan asks…" under a Make a plan already pressed said it a third time."""
        card, _ = helpers.run(ready_home(), "card")
        self.assertEqual(card["plan"]["text"], "")

    def test_with_no_agent_name_it_says_your_agent(self):
        home = ready_home()
        block = coach_of(home, env={"VITRUVIAN_AGENT_FILE": "/nonexistent/agent"})
        self.assertTrue(block["reason"].startswith("Your agent is writing your plan in a terminal window;"))

    def test_after_15_minutes_it_says_how_long_and_offers_a_way_out(self):
        """A run alive but slow (round 23: one whose terminal closed says so within a minute, test_run_gone)."""
        home = ready_home()
        StandIn(self, read(home, "request.json")["request_id"])
        age(home, "request.json", 20 * 60)
        block = coach_of(home)
        self.assertEqual(
            block["reason"], "Claude started your plan 20 minutes ago in a terminal window, and nothing has come back."
        )
        # D187: the link says what it stops, and acts in place, so no "›"
        self.assertEqual(
            (block["link"], block["action"], block["enabled"]), ("Stop waiting for this plan", "reset", False)
        )

    def test_just_under_15_minutes_it_does_not(self):
        home = ready_home()
        StandIn(self, read(home, "request.json")["request_id"])
        age(home, "request.json", 14 * 60)
        self.assertEqual(coach_of(home)["link"], "")

    def test_start_over_opens_make_a_plan(self):
        home = ready_home()
        age(home, "request.json", 20 * 60)
        out, code = helpers.run(home, "coach-reset")
        self.assertEqual((code, out), (0, {"ok": True}))
        block = coach_of(home)
        self.assertEqual((block["enabled"], block["reason"], block["link"]), (True, "", ""))

    def test_start_over_leaves_an_add_alone(self):
        home = added_home()
        helpers.run(home, "coach-reset")
        self.assertTrue(os.path.exists(os.path.join(home, "request.json")))
        self.assertEqual(read(home, "request.json")["kind"], "add")

    def test_the_verb_takes_no_arguments(self):
        self.assertEqual(helpers.run(ready_home(), "coach-reset", "x")[1], 1)

    def test_the_tab_runs_the_links_action(self):
        text = text_of("qml", "views", "Plan.qml")
        self.assertIn('root.host.run(["coach-reset"]', text)
        self.assertIn("root.coachLink(root.plan.coach.action)", text)


class UncheckedTest(unittest.TestCase):
    """U9: a valid plan.json with no plan-check was never accepted and nobody was told (M-105)."""

    def home_with_plan(self, seconds):
        home = ready_home()
        write_plan(home)
        age(home, "plan.json", seconds)
        return home

    def test_a_plan_no_check_read_says_so(self):
        block = coach_of(self.home_with_plan(5 * 60))
        self.assertEqual(block["reason"], views_plan.UNCHECKED)
        self.assertEqual(block["reason"], "Your agent wrote a plan but didn't run Vitruvian's check.")
        self.assertEqual((block["link"], block["action"], block["enabled"]), ("Rewrite plan ›", "rewrite", True))

    def test_a_plan_just_written_gets_time_for_its_check(self):
        block = coach_of(self.home_with_plan(5))
        self.assertEqual(block["reason"], RUNNING)

    def test_a_checked_plan_says_nothing(self):
        home = ready_home()
        b = read(home, "plan-brief.json")
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        age(home, "request.json", 6 * 60)
        age(home, "plan.json", 5 * 60)
        age(home, "plan-check.json", 4 * 60)
        self.assertEqual(coach_of(home)["reason"], "")

    def test_a_passed_plan_is_never_stuck(self):
        """Its request stays behind, as old as it likes: nothing is on its way any more."""
        home = ready_home()
        b = read(home, "plan-brief.json")
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        age(home, "request.json", jobs.STUCK_SECONDS + 60)
        age(home, "plan.json", 5 * 60)
        age(home, "plan-check.json", 4 * 60)
        self.assertEqual(jobs.stuck_minutes(Store(home)), 0)
        self.assertEqual(coach_of(home)["link"], "")

    def test_rewrite_plan_runs(self):
        home = self.home_with_plan(5 * 60)
        self.assertEqual(helpers.run(home, "coach")[1], 0)


class CleanStartTest(unittest.TestCase):
    """U9: `coach` reads the last reasons, then clears them, and the agent starts clean (N-5, M-106)."""

    def test_the_leftovers_go_and_the_reasons_reach_the_prompt(self):
        home = ready_home()
        b = read(home, "plan-brief.json")
        out, code = check(home, valid_plan(b, summary="too short"))
        self.assertEqual(code, 1, out)
        os.remove(os.path.join(home, "request.json"))
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        self.assertIn("failed plan-check", " ".join(out["command"]))
        self.assertFalse(os.path.exists(os.path.join(home, "plan.json")))
        self.assertFalse(os.path.exists(os.path.join(home, "plan-check.json")))


class AgentCommandTest(unittest.TestCase):
    """U9: a command that isn't installed used to launch into nothing (M-103)."""

    def env(self, agent_file, path):
        return {"VITRUVIAN_AGENT_FILE": agent_file, "PATH": path, "HOME": "/nonexistent"}

    def agent_file(self, line):
        path = os.path.join(helpers.new_home() + "-agent")
        with open(path, "w", encoding="utf-8") as f:
            f.write(line + "\n")
        return path

    def test_a_missing_command_is_refused_by_name(self):
        # whatever this machine's login shell finds: Omarchy r8441 installs claude at /usr/bin (round 42, T2)
        with mock.patch.object(launch, "in_login_path", return_value=False):
            out = launch.no_agent(self.env(self.agent_file("claude"), "/nonexistent"))
        self.assertIsNotNone(out)
        self.assertEqual(out["error"], "Claude isn't installed. Pick another agent.")
        self.assertEqual(out["pick"], launch.PICK)

    def test_an_installed_command_passes(self):
        folder = helpers.new_home()
        os.makedirs(folder)
        tool = os.path.join(folder, "myagent")
        with open(tool, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n")
        os.chmod(tool, 0o755)
        self.assertIsNone(launch.no_agent(self.env(self.agent_file("myagent --yes"), folder)))

    def test_no_agent_set_is_as_it_was(self):
        self.assertEqual(launch.no_agent(self.env("/nonexistent/file", "/bin"))["error"], "No default agent is set.")

    def test_a_dry_run_never_looks(self):
        env = {**self.env(self.agent_file("claude"), "/nonexistent"), "VITRUVIAN_DRY_LAUNCH": "1"}
        self.assertIsNone(launch.no_agent(env))


class QuietJobTest(unittest.TestCase):
    """U10: an Add that never answers and a killed import both ended in silence (M-107, M-111)."""

    def test_an_add_with_no_answer_names_its_document(self):
        """The agent's window still open, so the ten minutes end the wait, not a closed terminal (D207)."""
        home = added_home()
        req = read(home, "request.json")
        StandIn(self, req["request_id"])
        name = helpers.request_name(home)
        # the window waits 10 minutes for a proposal (D112), said here, not read from the code under test
        age(home, "request.json", 10 * 60 + 5)
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["job_notice"], f"Your agent didn't answer about {name}. Add it again.")

    def test_an_add_still_waiting_says_nothing(self):
        card, _ = helpers.run(added_home(), "card")
        self.assertEqual(card["job_notice"], "")

    def test_an_add_that_was_answered_says_nothing(self):
        home = added_home()
        age(home, "request.json", jobs.ADD_WAIT_SECONDS + 5)
        with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
            json.dump({"rows": []}, f)
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["job_notice"], "")

    def status_home(self, seconds, state="running"):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        with open(os.path.join(home, "status.json"), "w", encoding="utf-8") as f:
            json.dump({"state": state, "message": "Importing", "progress": 0.4}, f)
        age(home, "status.json", seconds)
        return home

    def test_a_stale_running_import_reads_as_stopped(self):
        card, _ = helpers.run(self.status_home(jobs.IMPORT_STALE_SECONDS + 5), "card")
        self.assertEqual(card["import"]["state"], "failed")
        self.assertEqual(card["import"]["message"], "The import stopped before it finished. Add the file again.")
        self.assertEqual(card["job_notice"], card["import"]["message"])

    def test_a_running_import_stays_running(self):
        card, _ = helpers.run(self.status_home(5), "card")
        self.assertEqual((card["import"]["state"], card["job_notice"]), ("running", ""))

    def test_a_finished_import_is_as_it_was(self):
        card, _ = helpers.run(self.status_home(jobs.IMPORT_STALE_SECONDS + 5, "done"), "card")
        self.assertEqual((card["import"]["state"], card["job_notice"]), ("done", ""))

    def test_the_window_shows_the_line(self):
        # round 18: where documents are added and listed, not on every view
        self.assertIn("root.card.job_notice", text_of("qml", "views", "Records.qml"))
        self.assertIn("root.host.card.job_notice", text_of("qml", "views", "AddPicker.qml"))


if __name__ == "__main__":
    unittest.main()
