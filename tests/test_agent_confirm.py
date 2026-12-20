"""Before an agent gets the record (round 69, the marketplace review of 0.1.14): Ask your agent and Make a plan ask
first, naming the agent by Omarchy's name for it, what it gets from this record and who else receives it. The question
writes nothing; only the window's own link opens the agent, and only the agent the question named."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import helpers
import scenarios
from standin_launcher import opens
from test_ask_brief import person
from test_ask_launch import WINDOW, ask
from test_coach import HOME_GYM, coach_home, profile_save
from test_local_reader import BIG, Models
from test_plan_answered import passed_home
from vitruvian import verbs_ask, verbs_coach

BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
# an agent's prompt carries this: a run under it is the agent's, never the person's
MARK = "Vitruvian request 01TESTREQUEST. Read the brief."
ANTHROPIC = "Claude sends it to Anthropic, unless you set Claude up with another provider."
# the words each refusal says, pinned here: the module they are in is new in round 69
CHANGED = "Your default agent changed since Vitruvian asked, so nothing opened. Try again."
WINDOW_ONLY = "Only the Ask button in Vitruvian's window opens your agent with your record."
AGENT_RUN = "Only you can make a plan, in Vitruvian's window: an agent's run can't."
ASK_GETS = "It gets your whole record: your height and your measurements, wearable data and labs with their dates."


def tree(home):
    """Every file under the record, with its size and time: what a read-only verb must leave as it was."""
    found = {}
    for folder, _, names in os.walk(home):
        # the store's lock, taken to check the agent, holds nothing
        for name in sorted(set(names) - {".lock"}):
            path = os.path.join(folder, name)
            st = os.stat(path)
            found[os.path.relpath(path, home)] = (st.st_size, st.st_mtime_ns)
    return found


def question(home, *args, env=None):
    """The question the window would show (`ask-confirm` unless `args` names another): it fails, never raises, where
    the verb doesn't ask."""
    out, code = helpers.run(home, *(args or ("ask-confirm",)), env=env, check=False)
    assert code == 0 and "confirm" in out, out
    return out["confirm"]


def a_home():
    home = helpers.new_home()
    helpers.write_index(home, person())
    return home


def plan_home():
    """6'2" with every tape site, Your setup with a town and Limits, and a birth year."""
    home = coach_home()
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    return home


class AgentTest(unittest.TestCase):
    """The agent by its name, and its provider only where the agent is its maker's own."""

    def agent(self, line):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "agent")
        with open(path, "w", encoding="utf-8") as f:
            f.write(line + "\n")
        return {"VITRUVIAN_AGENT_FILE": path}

    def asked(self, line):
        return question(a_home(), env=self.agent(line))

    def test_claude(self):
        confirm = self.asked("claude")
        self.assertEqual(confirm["text"], f"Ask Claude? {ASK_GETS} {ANTHROPIC}")
        self.assertEqual(
            {k: confirm[k] for k in ("job", "agent", "go", "cancel", "seconds")},
            {"job": "ask", "agent": "claude", "go": "Ask", "cancel": "Cancel", "seconds": 60},
        )

    def test_each_makers_own_agent_names_its_maker(self):
        for line, said in (
            ("codex", "Codex sends it to OpenAI, unless you set Codex up with another provider."),
            ("agy", "Antigravity sends it to Google, unless you set Antigravity up with another provider."),
            ("gemini", "Gemini sends it to Google, unless you set Gemini up with another provider."),
            ("grok", "Grok sends it to xAI, unless you set Grok up with another provider."),
            ("/usr/bin/claude --model x", ANTHROPIC),
        ):
            with self.subTest(line=line):
                self.assertTrue(self.asked(line)["text"].endswith(f"{ASK_GETS} {said}"))

    def test_an_agent_that_runs_any_model_names_none(self):
        for line, who in (("opencode", "OpenCode"), ("pi", "Pi"), ("crush", "Crush"), ("mycli", "Mycli")):
            with self.subTest(line=line):
                text = self.asked(line)["text"]
                self.assertEqual(
                    text, f"Ask {who}? {ASK_GETS} If {who} uses a hosted model, that provider receives it."
                )

    def test_the_local_model(self):
        models = Models(self)
        models.last(BIG)
        self.assertEqual(
            question(a_home(), env={**self.agent("local"), **models.env()})["text"],
            f"Ask the local model (Qwen3 30B) on this computer? {ASK_GETS} It runs on this computer, and nothing goes "
            "to a provider.",
        )

    def test_the_agent_named_is_the_one_its_link_opens(self):
        env = self.agent("codex")
        home = a_home()
        self.assertEqual(question(home, env=env)["agent"], "codex")
        out, code = helpers.run(home, "ask", "--agent", "codex", env={**WINDOW, **env})
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("codex"))


class GetsTest(unittest.TestCase):
    """What the agent gets is listed from what this record holds, never more than it holds."""

    def test_only_a_height(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        self.assertTrue(question(home)["text"].startswith("Ask Claude? It gets your whole record: your height. "))

    def test_a_setup_and_an_age(self):
        home = plan_home()
        self.assertEqual(
            question(home)["text"],
            "Ask Claude? It gets your whole record: your height and age, your measurements with their dates, and Your "
            f"setup with its town and Limits. {ANTHROPIC}",
        )

    def test_a_plan_on_file(self):
        home, _ = passed_home()
        self.assertEqual(
            question(home)["text"],
            "Ask Claude? It gets your whole record: your height and age, your measurements with their dates, your "
            f"plan, and Your setup with its town and Limits. {ANTHROPIC}",
        )

    def test_a_setup_with_no_limits_or_town(self):
        home = coach_home()
        setup = dict(HOME_GYM, limits="", where={"kind": "home", "place": ""})
        out, code = profile_save(home, setup)
        self.assertEqual(code, 0, out)
        self.assertIn("your measurements with their dates, and Your setup. Claude", question(home)["text"])

    def test_the_brief_holds_no_more_than_the_question_says(self):
        """Every section of the ask brief is one the question names, or Vitruvian's own words and figures from them."""
        home = plan_home()
        out, code = ask(home)
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "ask-brief.json"), encoding="utf-8") as f:
            brief = json.load(f)
        self.assertEqual(set(brief["person"]), {"height", "age_years"})
        self.assertNotIn("birth_year", json.dumps(brief))

    def test_an_and_inside_a_part_puts_a_comma_before_the_last(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        self.assertTrue(
            question(home)["text"].startswith(
                "Ask Claude? It gets your whole record: your height and age, and Your setup with its town and Limits. "
            ),
            out,
        )


class AskWritesNothingTest(unittest.TestCase):
    """The question writes nothing and opens nothing; only the window's own Ask does, for the agent it named."""

    def test_the_question_writes_nothing(self):
        home = a_home()
        before = tree(home)
        out, code = helpers.run(home, "ask-confirm")
        self.assertEqual(code, 0, out)
        self.assertNotIn("command", out)
        self.assertEqual(tree(home), before)

    def test_it_never_creates_the_folder(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "ask-confirm", check=False)
        self.assertEqual((code, out.get("error")), (1, verbs_ask.NO_HEIGHT))
        self.assertFalse(os.path.exists(home))

    def test_ask_needs_the_agent_its_question_named(self):
        home = a_home()
        before = tree(home)
        out, code = helpers.run(home, "ask", env=WINDOW, check=False)
        self.assertEqual((code, out.get("error")), (1, "usage: ask --agent AGENT [--local-model MODEL]"))
        self.assertEqual(tree(home), before)

    def test_a_terminal_opens_nothing(self):
        home = a_home()
        before = tree(home)
        out, code = helpers.run(home, "ask", "--agent", "claude", check=False)
        self.assertEqual((code, out.get("error")), (1, WINDOW_ONLY))
        self.assertEqual(tree(home), before)

    def test_an_agents_run_opens_nothing(self):
        home = a_home()
        before = tree(home)
        script = '"$0" ask --agent claude; rc=$?; : done; exit $rc'
        env = helpers.engine_env(home, env=WINDOW)
        proc = subprocess.run(["bash", "-c", script, BIN, MARK], capture_output=True, text=True, env=env)
        out = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, out.get("error")), (1, WINDOW_ONLY), out)
        self.assertEqual(tree(home), before)

    def test_another_agent_since_the_question_opens_nothing(self):
        home = a_home()
        before = tree(home)
        out, code = helpers.run(home, "ask", "--agent", "codex", env=WINDOW, check=False)
        self.assertEqual((code, out.get("error")), (1, CHANGED))
        self.assertEqual(tree(home), before)

    def test_no_agent_set_keeps_its_notice_and_asks_nothing(self):
        home = a_home()
        out, code = helpers.run(home, "ask-confirm", env={"VITRUVIAN_AGENT_FILE": os.path.join(home, "none")})
        self.assertEqual(code, 1, out)
        self.assertEqual((out["error"], "confirm" in out), ("No default agent is set.", False))
        self.assertIn("pick", out)


class PlanQuestionTest(unittest.TestCase):
    """Make a plan asks the same way: its question writes nothing, and Your setup, Your details or a plan that answers
    this brief already come first, as Make a plan's own did."""

    def test_the_question(self):
        home = plan_home()
        before = tree(home)
        out, code = helpers.run(home, "coach-confirm")
        self.assertEqual(code, 0, out)
        self.assertEqual(
            out["confirm"]["text"],
            "Make a plan with Claude? It gets a summary of your record: your height and age, your latest measurements "
            f"and 4-week changes, and Your setup with its town and Limits. {ANTHROPIC}",
        )
        self.assertEqual((out["confirm"]["job"], out["confirm"]["go"]), ("coach", "Make a plan"))
        self.assertEqual(tree(home), before)

    def test_a_plan_that_answers_this_brief_asks_nothing_of_the_agent(self):
        """Round 77: it asks only whether to replace the plan; Make a plan's own question, naming the agent, comes after
        Write a new plan."""
        home, _ = passed_home()
        out, code = helpers.run(home, "coach-confirm", check=False)
        asked = out.get("confirm") or {}
        self.assertEqual((code, out.get("current"), asked.get("job")), (0, True, "current"), out)
        self.assertNotIn("agent", asked)
        self.assertNotIn("how", asked)
        self.assertNotIn("link", out)

    def test_rewrite_plan_asks_and_names_the_last_plan(self):
        home, _ = passed_home()
        self.assertEqual(
            question(home, "coach-confirm", "--rewrite")["text"],
            "Make a plan with Claude? It gets a summary of your record: your height and age, your latest measurements "
            f"and 4-week changes, your last plan, and Your setup with its town and Limits. {ANTHROPIC}",
        )

    def test_it_never_creates_the_folder(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "coach-confirm", check=False)
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(home))

    def test_your_setup_first(self):
        out, code = helpers.run(coach_home(), "coach-confirm", check=False)
        self.assertEqual((code, out.get("error"), out.get("setup")), (1, verbs_coach.NO_SETUP, True))

    def test_your_details_first(self):
        home = coach_home()
        out, code = profile_save(home, HOME_GYM, birth_year=None)
        self.assertEqual(code, 0, out)
        out, code = helpers.run(home, "coach-confirm", check=False)
        self.assertEqual((code, out.get("error"), out.get("details")), (1, verbs_coach.NO_BIRTH_YEAR, True))

    def test_another_agent_since_the_question_opens_nothing(self):
        home = plan_home()
        before = tree(home)
        out, code = helpers.run(home, "coach", "--agent", "codex", check=False)
        self.assertEqual((code, out.get("error")), (1, CHANGED))
        self.assertEqual(tree(home), before)

    def test_the_agent_it_named_makes_the_plan(self):
        out, code = helpers.run(plan_home(), "coach", "--rewrite", "--agent", "claude")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:-1], opens("claude"))

    def test_an_agents_run_makes_no_plan(self):
        home = plan_home()
        before = tree(home)
        script = '"$0" coach; rc=$?; : done; exit $rc'
        proc = subprocess.run(
            ["bash", "-c", script, BIN, MARK], capture_output=True, text=True, env=helpers.engine_env(home)
        )
        out = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, out.get("error")), (1, AGENT_RUN), out)
        self.assertEqual(tree(home), before)


class AddTest(unittest.TestCase):
    """Add a document already asked before a drop is sent (round 36); it now says who else receives it, as Ask and
    Make a plan do, and its paragraph names the agent."""

    def test_a_drop_names_the_provider(self):
        home = a_home()
        path = os.path.join(helpers.FIXTURES, "downloads", "synthetic-lab-report.pdf")
        out, code = helpers.run(home, "add-ask", path)
        self.assertEqual(code, 0, out)
        self.assertTrue(
            out["text"].endswith(f"Claude reads all of it, including your name and anything else on it. {ANTHROPIC}"),
            out,
        )

    def test_the_paragraph_names_the_agent_and_its_provider(self):
        out, _ = helpers.run(a_home(), "readers")
        self.assertIn("A document sent to Claude is different: Claude reads all of it", out.get("privacy", ""))
        self.assertIn(
            "Claude sends what it reads to Anthropic, unless you set Claude up with another provider.",
            out.get("privacy", ""),
        )

    def test_with_the_local_model_set_the_way_to_share_less_is_the_part(self):
        home = a_home()
        folder = os.path.join(os.path.dirname(home), "agent")
        with open(folder, "w", encoding="utf-8") as f:
            f.write("local\n")
        out, _ = helpers.run(home, "readers", env={"VITRUVIAN_AGENT_FILE": folder})
        self.assertTrue(out.get("privacy", "").endswith("add only the part with the results."), out)

    def test_with_no_agent_it_says_your_agent(self):
        home = a_home()
        out, _ = helpers.run(home, "readers", env={"VITRUVIAN_AGENT_FILE": os.path.join(home, "none")})
        self.assertIn("A document sent to your agent is different: your agent reads all of it", out.get("privacy", ""))
        self.assertNotIn("sends what it reads", out.get("privacy", ""))


class WindowSourceTest(unittest.TestCase):
    """The bar opens the window's question, never an agent; the window runs ask and coach only from its own link."""

    def qml(self, *parts):
        with open(os.path.join(helpers.REPO, "qml", *parts), encoding="utf-8") as f:
            return f.read()

    def test_the_bar_never_runs_ask_or_coach(self):
        text = self.qml("BarWidget.qml")
        for verb in ('["ask"', '["coach"', '"ask-confirm"', '"coach-confirm"'):
            self.assertNotIn(verb, text)
        self.assertIn('openWindow("plan", "coach")', text)
        self.assertIn('openWindow("", "ask")', text)

    def test_the_window_runs_ask_and_coach_only_with_the_agent_named(self):
        """With the flags its question passes back: the agent, and the local model's model and computer (round 75)."""
        text = self.qml("Panel.qml")
        self.assertIn('run(["ask"].concat(how)', text)
        self.assertIn('run((rewrite === true ? ["coach", "--rewrite"] : ["coach"]).concat(how)', text)
        self.assertNotIn('run(["ask"], ', text)
        self.assertIn("root.askNow(asked.how);", text)
        self.assertIn("root.coachNow(asked.how, asked.rewrite);", text)
        self.assertEqual(text.count('"--agent"'), 0)

    def test_a_held_key_answers_one_question(self):
        """A held Enter or Esc answers the question shown, never the one after it (round 77).

        Write a new plan's next question is Make a plan's own, whose yes sends the record. The rig's presses are single,
        so this reads the source: a key held down repeats, and a Shortcut acts on each repeat unless told not to.
        """
        blocks = [b.split("}", 1)[0] for b in self.qml("Panel.qml").split("Shortcut {")[1:]]
        answering = [b for b in blocks if "root.answerQuestion(" in b]
        self.assertEqual(len(answering), 2, answering)
        for block in answering:
            self.assertIn("autoRepeat: false", block)


if __name__ == "__main__":
    unittest.main()
