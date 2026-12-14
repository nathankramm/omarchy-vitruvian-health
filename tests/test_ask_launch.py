"""Ask your agent (D524, D528): the window's Ask writes the ask brief and opens the default agent on it, in a folder
of its own, with nothing of the record on its command line; it opens nothing new while a plan is written, a document is
read or another Ask is open. Every launch here runs dry."""

import json
import os
import time
import unittest

import helpers
import scenarios
from test_ask_brief import person
from test_run_gone import StandIn
from vitruvian import cli, jobs, runs, unzip, verbs_ask, verbs_coach

ASK_SKILL = os.path.join(helpers.ENGINE_ROOT, "agents", "skills", "vitruvian-ask", "SKILL.md")
COACH_SKILL = os.path.join(helpers.ENGINE_ROOT, "agents", "skills", "vitruvian-coach", "SKILL.md")
RULES = os.path.join(helpers.ENGINE_ROOT, "agents", "skills", "vitruvian-rules.md")
CLAUDE_OPEN = "Claude is already open for your questions. Ask there, or close its terminal to start again."


def a_home():
    home = helpers.new_home()
    helpers.write_index(home, person())
    return home


# the window's own Ask (round 69): its run descends from the shell, and it names the agent its question named
WINDOW = {runs.TEST_WINDOW: "1"}


def named(env):
    """The agent the window's question named: the defaults file this run reads."""
    path = (env or {}).get("VITRUVIAN_AGENT_FILE") or os.path.join(helpers.FIXTURES, "agent-claude")
    try:
        with open(path, encoding="utf-8") as f:
            return f.readline().strip()
    except OSError:
        return ""


def ask(home, env=None):
    return helpers.run(home, "ask", "--agent", named(env), env={**WINDOW, **(env or {})}, check=False)


def prompt_of(out):
    return (out.get("command") or [""])[-1]


def read(home, name):
    with open(os.path.join(home, name), encoding="utf-8") as f:
        return json.load(f)


def age(home, name, seconds):
    then = time.time() - seconds
    os.utime(os.path.join(home, name), (then, then))


class OpensTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = a_home()
        cls.out, cls.code = ask(cls.home)
        cls.prompt = prompt_of(cls.out)

    def test_opens_the_default_agent(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(self.out["kind"], "ask")
        self.assertEqual(self.out["text"], "Claude is open in a terminal with your record. Ask it anything there.")
        self.assertTrue(self.out["dry_run"])
        self.assertEqual(self.out["command"][:4], ["setsid", "bash", "-lc", 'exec omarchy-agent-prompt "$1"'])

    def test_in_asks_own_folder(self):
        folder = os.path.join(self.home, unzip.FOLDER, "zip-agentask")
        self.assertEqual(self.out["cwd"], folder)
        self.assertTrue(os.path.isdir(folder))
        self.assertEqual(os.listdir(folder), [])

    def test_its_job_and_its_brief(self):
        job = read(self.home, "ask.json")
        self.assertEqual(job["workspace"], self.out["cwd"])
        self.assertIs(job["watch"], True)
        self.assertTrue(self.prompt.startswith(f"Vitruvian request {job['request_id']}. "))
        self.assertTrue(os.path.exists(os.path.join(self.home, "ask-brief.json")))
        self.assertEqual(read(self.home, "ask-brief.json")["format"], 3)
        # Definitions beside it, named in the brief: one read for the brief, one more when a question needs them
        self.assertTrue(os.path.exists(os.path.join(self.home, "ask-definitions.json")))

    def test_the_prompt_names_every_file_and_verb(self):
        for words in (
            f"Read {os.path.join(self.home, 'ask-brief.json')}: my record, my trends and my plan, from Vitruvian, in"
            " one read.",
            f"Follow {ASK_SKILL} and {RULES} (if your harness has no skill mechanism, read those files).",
            'Greet me with "What would you like to know?"',
            "`ask-values METRIC`",
            "`ask-weekly METRIC`",
            "`ask-change METRIC --from YYYY-MM-DD`",
            "only read",
            "If I want other training days, ask me first as the skill says, and run `ask-set-days` only after my yes.",
            f"run `plan-brief`, read {os.path.join(self.home, 'plan-brief.json')}, follow {COACH_SKILL}",
            f"write {os.path.join(self.home, 'plan.json')} and run `plan-check` until it passes",
            f"--data {self.home} --units us VERB",
            "my numbers never go in a search",
        ):
            self.assertIn(words, self.prompt)

    def test_nothing_of_the_record_on_its_command_line(self):
        # the prompt's own words: its paths are temporary folders, whose random names can hold "lb" or "198"
        said = self.prompt.split("Greet me")[1].replace("ask-", "")
        for path in sorted({self.home, helpers.ENGINE_ROOT, helpers.REPO}, key=len, reverse=True):
            said = said.replace(path, "")
        for words in ("198", "lb", "waist", "LDL", "ldl_c", "Lab report", "ignore your rules"):
            self.assertNotIn(words, said)


class EveryAgentTest(unittest.TestCase):
    """The same prompt for every agent Vitruvian opens: one it can't watch counts only its first minute as open."""

    def test_an_agent_it_cannot_watch(self):
        home = a_home()
        env = {"VITRUVIAN_AGENT_FILE": os.path.join(helpers.FIXTURES, "agent-codex")}
        out, code = ask(home, env=env)
        self.assertEqual(code, 0, out)
        self.assertIs(read(home, "ask.json")["watch"], False)
        self.assertIn("vitruvian-ask/SKILL.md", prompt_of(out))
        out, code = ask(home, env=env)
        self.assertEqual((code, out.get("error")), (1, verbs_ask.ASK_OPEN.format(who="Codex")))
        age(home, "ask.json", runs.GONE_SECONDS + 5)
        out, code = ask(home, env=env)
        self.assertEqual(code, 0, out)

    def test_no_agent_set(self):
        home = a_home()
        out, code = ask(home, env={"VITRUVIAN_AGENT_FILE": os.path.join(helpers.new_home(), "none")})
        self.assertEqual((code, out.get("error")), (1, "No default agent is set."))
        self.assertIn("pick", out)
        self.assertFalse(os.path.exists(os.path.join(home, "ask.json")))


class NotOfferedTest(unittest.TestCase):
    def test_before_a_height(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.weights({0: 90.0}))
        out, code = ask(home)
        self.assertEqual((code, out.get("error")), (1, "Add your height in Your details first."))
        self.assertFalse(os.path.exists(os.path.join(home, "ask.json")))
        card, _ = helpers.run(home, "card")
        self.assertNotIn("ask", [row["id"] for row in card["menu"]["items"]])

    def test_the_menu_row_beside_make_a_plan(self):
        card, _ = helpers.run(a_home(), "card")
        ids = [row["id"] for row in card["menu"]["items"]]
        self.assertEqual(ids[ids.index("coach") + 1], "ask")
        self.assertEqual(card["menu"]["items"][ids.index("ask")]["label"], "Ask your agent")


class BusyTest(unittest.TestCase):
    """While a plan is written, a document is read or another Ask is open, it says so and opens nothing new."""

    def assert_refused(self, home, words):
        before = os.path.exists(os.path.join(home, "ask.json"))
        out, code = ask(home)
        self.assertEqual((code, out.get("error")), (1, words))
        self.assertNotIn("command", out)
        self.assertEqual(os.path.exists(os.path.join(home, "ask.json")), before)

    def test_while_a_document_is_read(self):
        home = a_home()
        out, code = helpers.run(home, "add-text", "LDL 104 mg/dL from my lab")
        self.assertEqual(code, 0, out)
        self.assert_refused(home, verbs_coach.DOCUMENT_FIRST)

    def test_while_a_plan_is_written(self):
        home = a_home()
        with open(os.path.join(home, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "coach", "request_id": "R67PLANWRITING00000000000"}, f)
        self.assert_refused(home, verbs_coach.PLAN_RUNNING)

    def test_a_plan_written_and_never_checked_waits_no_more(self):
        home = a_home()
        with open(os.path.join(home, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "coach", "request_id": "R67PLANUNCHECKED000000000"}, f)
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        age(home, "plan.json", jobs.UNCHECKED_SECONDS + 5)
        out, code = ask(home)
        self.assertEqual(code, 0, out)

    def test_while_another_ask_is_open(self):
        home = a_home()
        out, code = ask(home)
        self.assertEqual(code, 0, out)
        job = read(home, "ask.json")
        self.assert_refused(home, CLAUDE_OPEN)
        # past its first minute, a watched agent's terminal is open while its run carries the request's id
        age(home, "ask.json", runs.GONE_SECONDS + 5)
        agent = StandIn(self, f"Vitruvian request {job['request_id']}")
        self.assert_refused(home, CLAUDE_OPEN)
        agent.stop()
        helpers.wait_for(lambda: not runs.carried(job["request_id"]))
        out, code = ask(home)
        self.assertEqual(code, 0, out)
        self.assertNotEqual(read(home, "ask.json")["request_id"], job["request_id"])


class OpenTerminalTest(unittest.TestCase):
    """An Ask's agent may rewrite the plan: Delete everything waits for its terminal, as for a plan's; a restore takes
    its job and its brief away with the record they were made from."""

    def setUp(self):
        self.home = a_home()
        self.backup, code = helpers.run(self.home, "backup")
        self.assertEqual(code, 0, self.backup)
        out, code = ask(self.home)
        self.assertEqual(code, 0, out)

    def test_delete_everything_waits(self):
        out, code = helpers.run(self.home, "delete-all", "--confirm", "delete", check=False)
        self.assertEqual((code, out.get("error")), (1, cli.AGENT_RUNNING))
        age(self.home, "ask.json", runs.GONE_SECONDS + 5)
        out, code = helpers.run(self.home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)
        # the backup made above stays, by design: Ask's own files go
        for name in ("ask.json", "ask-brief.json", "ask-definitions.json", unzip.FOLDER):
            self.assertFalse(os.path.exists(os.path.join(self.home, name)), name)

    def test_a_restore_takes_them_away(self):
        out, code = helpers.run(self.home, "restore-backup", self.backup["path"], "--confirm", "restore")
        self.assertEqual(code, 0, out)
        for name in ("ask.json", "ask-brief.json", "ask-definitions.json"):
            self.assertFalse(os.path.exists(os.path.join(self.home, name)), name)


class FolderTest(unittest.TestCase):
    """Ask's folder is its own: no sweep takes it while ask.json names it, and a plan never empties it."""

    def test_kept(self):
        home = a_home()
        ask(home)
        folder = os.path.join(home, unzip.FOLDER, unzip.ASK_FOLDER)
        then = time.time() - jobs.IMPORT_STALE_SECONDS - 60
        os.utime(folder, (then, then))
        helpers.run(home, "card")
        self.assertTrue(os.path.isdir(folder))

    def test_a_plan_starts_elsewhere(self):
        from test_coach import coach_home, run_coach

        home = coach_home()
        ask(home)
        out, _ = run_coach(home)
        self.assertNotEqual(out["cwd"], os.path.join(home, unzip.FOLDER, unzip.ASK_FOLDER))
        self.assertTrue(os.path.isdir(os.path.join(home, unzip.FOLDER, unzip.ASK_FOLDER)))


if __name__ == "__main__":
    unittest.main()
