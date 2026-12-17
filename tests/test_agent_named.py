"""Round 74, #17946 (the marketplace review of 0.1.19): one snapshot of the agent for the name the person sees and for
the launch. The question's agent was checked, then omarchy-agent-prompt looked the default agent up again as it opened:
a default changed between the two got the health document. Now every launch names its agent to Omarchy's launcher
(`omarchy-agent --agent <line>`), the line the question named or, where no question names one, the one read once at the
click. Each test changes the default agent after Vitruvian's check, runs the very command Vitruvian would
(tests/standin_launcher.py: stand-ins only), and sees which agent opened. An agent gone, or one Omarchy can't open,
gets nothing, and neither does any other."""

import json
import os
import zipfile
from unittest import main, mock

import helpers
from standin_launcher import Launcher
from test_agent_confirm import a_home, plan_home, tree
from test_ask_launch import WINDOW
from test_local_reader import BIG
from test_plan_answered import passed_home
from test_reader_named import Reading, a_document
from vitruvian import agent, cli, localmodel, verbs_add, verbs_ask, verbs_coach

GONE = "Claude isn't installed, so nothing was sent. Pick another agent."
CANT = "Omarchy can't open Claude, so nothing was sent. Pick another agent."
TOO_OLD = "This version of Omarchy can't open an agent by name, so nothing was sent. Update Omarchy, then try again."
NO_MODEL = "The local model isn't set up on this computer, so nothing was sent. Pick another agent."


class Named(Reading):
    """Claude is the default agent and Codex is installed too; a local model is offered."""

    def setUp(self):
        super().setUp()
        # Pi is there too: Omarchy opens its local model in it
        self.launcher = Launcher(agents=("claude", "codex", "pi"))
        self.env = {**self.models.env(), **self.launcher.env()}

    def opens(self, out, code, who="claude", name="Claude", model=""):
        """Vitruvian answered; then Codex becomes the default, and the command runs: the agent it named opens, alone,
        with the prompt it was given, and the default is never asked."""
        self.assertEqual(code, 0, out)
        self.launcher.default("codex")
        self.assertTrue(self.launcher.run(out.get("command")), out)
        opened = self.launcher.opened()
        self.assertEqual([(a, m) for a, m, _ in opened], [(who, model)], out["command"])
        self.assertEqual(opened[0][2], out["command"][-1])
        self.assertEqual(self.launcher.default_asked(), 0)
        self.assertEqual(out.get("agent_name"), name)

    def request(self, name="request.json"):
        with open(os.path.join(self.home, name), encoding="utf-8") as f:
            return json.load(f)

    def card(self):
        out, code = self.run_("card")
        self.assertEqual(code, 0, out)
        return out


class EveryLaunchTest(Named):
    """One test a path that opens an agent: the default changed between Vitruvian's check and the launch."""

    def test_a_document_dropped_picked_or_listed(self):
        path = a_document()
        asked = self.asked(path)
        self.assertTrue(asked["title"].startswith("Send synthetic-lipids.txt to Claude?"), asked)
        self.opens(*self.run_("add", path, *asked["how"]))

    def test_several_documents_dropped_together(self):
        paths = [a_document(), a_document("synthetic-visit.txt", "BP 118/76\n")]
        asked = self.asked(*paths)
        self.assertEqual(asked["title"], "Send 2 files to Claude?")
        self.opens(*self.run_("add-many", *paths, *asked["how"]))

    def test_a_zip_that_isnt_an_export(self):
        path = os.path.join(os.path.dirname(a_document()), "labs.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("synthetic-lipids.txt", "LDL 104 mg/dL\n")
        self.opens(*self.run_("add", path, *self.asked(path)["how"]))

    def test_or_type_it(self):
        readers, _ = self.run_("readers")
        self.assertIn("A document sent to Claude is different", readers["privacy"])
        self.opens(*self.run_("add-text", "BP 128/82 this morning", *readers["how"]["agent"]))

    def test_the_memory_questions_read_with(self):
        self.choose("local")
        self.models.free(9.4)
        path = a_document()
        out, code = self.run_("add", path, *self.asked(path)["how"])
        ask = out.get("memory_ask") or {}
        self.assertEqual((code, ask.get("other")), (1, "Read with Claude"), out)
        self.opens(*self.run_("add", path, *ask["other_how"]))

    def test_an_add_typed_in_a_terminal(self):
        self.opens(*self.run_("add", a_document()))

    def test_make_a_plan(self):
        self.home = plan_home()
        asked, _ = self.run_("coach-confirm")
        self.assertEqual(asked["confirm"]["title"], "Make a plan with Claude?")
        self.opens(*self.run_("coach", "--agent", asked["confirm"]["agent"]))

    def test_rewrite_plan(self):
        self.home, _ = passed_home()
        asked, _ = self.run_("coach-confirm", "--rewrite")
        self.assertEqual(asked["confirm"]["title"], "Make a plan with Claude?")
        self.opens(*self.run_("coach", "--rewrite", "--agent", asked["confirm"]["agent"]))

    def test_a_plan_asked_for_in_a_terminal(self):
        self.home = plan_home()
        self.opens(*self.run_("coach"))

    def test_ask_your_agent(self):
        self.home = a_home()
        asked, _ = self.run_("ask-confirm")
        self.assertEqual(asked["confirm"]["title"], "Ask Claude?")
        out, code = self.run_("ask", "--agent", asked["confirm"]["agent"], env={**self.env, **WINDOW})
        self.assertEqual(out.get("text"), "Claude is open in a terminal with your record. Ask it anything there.")
        self.opens(out, code)

    def test_test_it(self):
        self.opens(*self.run_("agent-test"))
        # the button names the agent the click opened, not the default since
        self.assertEqual(self.card()["onboarding"].get("agent_testing"), "Testing Claude…")

    def test_a_read_by_the_local_model(self):
        self.choose("local")
        path = a_document()
        out, code = self.run_("add", path, *self.asked(path)["how"])
        self.opens(out, code, who="local", name="the local model", model=BIG)


class ReadOnceTest(Named):
    """The default agent changes inside Vitruvian's own run, right after it was read: it is read once, so the check, the
    words, the request and the launch are all the first one's."""

    def once(self, verb, args, home=None, env=None):
        ctx = cli.Ctx(helpers.engine_env(home or self.home, env={**self.env, **(env or {})}), "", "us")
        reads = []

        def changing(_env):
            reads.append("codex" if reads else "claude")
            return reads[-1]

        with mock.patch.object(agent, "default_agent", changing):
            out, code = verb(ctx, args)
        self.assertEqual(reads, ["claude"], out)
        self.opens(out, code)
        return out

    def test_a_document(self):
        path = a_document()
        how = ["--reader", "agent", "--agent", "claude"]
        self.once(verbs_add.VERBS["add"], [path, *how])
        self.assertEqual((self.request().get("agent"), self.request()["watch"]), ("claude", True))

    def test_a_plan(self):
        self.home = plan_home()
        self.once(verbs_coach.verb_coach, ["--agent", "claude"])
        self.assertEqual((self.request().get("agent"), self.request()["watch"]), ("claude", True))

    def test_ask(self):
        self.home = a_home()
        out = self.once(verbs_ask.verb_ask, ["--agent", "claude"], env=WINDOW)
        self.assertTrue(out["text"].startswith("Claude is open in a terminal"), out)
        self.assertEqual(self.request("ask.json").get("agent"), "claude")

    def test_test_it(self):
        self.once(verbs_coach.verb_agent_test, [])
        self.assertEqual(self.request("agent-test.json").get("agent"), "claude")

    def questions(self, verb, args):
        """What a question says and what its answer passes, its default changed right after it was read."""
        ctx = cli.Ctx(helpers.engine_env(self.home, env=self.env), "", "us")
        reads = []

        def changing(_env):
            reads.append("codex" if reads else "claude")
            return reads[-1]

        with mock.patch.object(agent, "default_agent", changing):
            out, code = verb(ctx, args)
        self.assertEqual(code, 0, out)
        return out

    def test_a_question_passes_the_agent_it_names(self):
        out = self.questions(verbs_add.VERBS["add-ask"], [a_document()])
        self.assertTrue(out["title"].endswith("to Claude?"), out)
        self.assertEqual(out["how"], ["--reader", "agent", "--agent", "claude"])

    def test_or_type_its_paragraph_and_flags_are_one_agent_s(self):
        out = self.questions(verbs_add.VERBS["readers"], [])
        self.assertIn("A document sent to Claude is different", out["privacy"])
        self.assertEqual(out["how"]["agent"], ["--reader", "agent", "--agent", "claude"])
        self.assertEqual(out["offer"]["choices"][0]["label"], "Claude")


class ChangedBeforeTheAnswerTest(Named):
    """The default changed while the question was open: the answer is refused (round 73, D562), so the new default gets
    nothing, and nor does the agent named."""

    def refused(self, *args, env=None):
        self.launcher.default("codex")
        before = tree(self.home)
        out, code = self.run_(*args, env=env)
        self.assertEqual(code, 1, out)
        self.assertIn("Your default agent changed", out.get("error", ""))
        self.assertNotIn("command", out)
        self.assertEqual((tree(self.home), self.launcher.opened()), (before, []))

    def test_a_document(self):
        path = a_document()
        self.refused("add", path, *self.asked(path)["how"])

    def test_several_documents(self):
        paths = [a_document(), a_document("synthetic-visit.txt")]
        self.refused("add-many", *paths, *self.asked(*paths)["how"])

    def test_a_plan(self):
        self.home = plan_home()
        asked, _ = self.run_("coach-confirm")
        self.refused("coach", "--agent", asked["confirm"]["agent"])

    def test_ask(self):
        self.home = a_home()
        asked, _ = self.run_("ask-confirm")
        self.refused("ask", "--agent", asked["confirm"]["agent"], env={**self.env, **WINDOW})

    def test_a_new_default_that_is_gone_is_not_the_one_named(self):
        """The refusal is about the agent the question named, never "Codex isn't installed"."""
        self.home = plan_home()
        asked, _ = self.run_("coach-confirm")
        self.launcher.uninstall("codex")
        self.refused("coach", "--agent", asked["confirm"]["agent"])


class NoLongerThereTest(Named):
    """The agent named is gone, or Omarchy can't open it: nothing is read, nothing is sent, and never to another."""

    def refused(self, *args, said=GONE, env=None, pick=True):
        before = tree(self.home)
        out, code = self.run_(*args, env=env)
        self.assertEqual((code, out.get("error")), (1, said), out)
        self.assertEqual("pick" in out, pick, out)
        self.assertNotIn("command", out)
        self.assertEqual((tree(self.home), self.launcher.opened()), (before, []))

    def test_a_document(self):
        path = a_document()
        how = self.asked(path)["how"]
        self.launcher.uninstall("claude")
        self.refused("add", path, *how)
        self.refused("add-text", "BP 128/82 this morning", *how)

    def test_a_plan(self):
        self.home = plan_home()
        asked, _ = self.run_("coach-confirm")
        self.launcher.uninstall("claude")
        self.refused("coach", "--agent", asked["confirm"]["agent"])

    def test_ask(self):
        self.home = a_home()
        asked, _ = self.run_("ask-confirm")
        self.launcher.uninstall("claude")
        self.refused("ask", "--agent", asked["confirm"]["agent"], env={**self.env, **WINDOW})

    def test_test_it(self):
        self.launcher.uninstall("claude")
        self.refused("agent-test")

    def test_no_question_names_an_agent_that_cant_open(self):
        self.home = a_home()
        self.launcher.uninstall("claude")
        self.refused("ask-confirm")

    def test_one_omarchy_cant_open(self):
        self.launcher.refuses("claude")
        self.refused("add", a_document(), said=CANT)

    def test_an_omarchy_that_opens_only_the_default(self):
        """An omarchy-agent from before --agent: it could open only the default, so nothing is opened."""
        self.launcher.without("--agent", "--check")
        self.refused("add", a_document(), said=TOO_OLD, pick=False)

    def test_an_omarchy_with_no_check_still_opens_the_one_named(self):
        self.launcher.without("--check")
        out, code = self.run_("add", a_document())
        self.launcher.without()
        self.opens(out, code)

    def test_the_local_model(self):
        """A document the local model reads goes by name too: to nobody where Omarchy can't open it, or Pi is gone."""
        self.choose("local")
        path = a_document()
        how = self.asked(path)["how"]
        self.launcher.without("--agent", "--check")
        self.refused("add", path, *how, said=TOO_OLD, pick=False)
        self.launcher.without()
        self.launcher.refuses("local")
        self.refused(
            "add", path, *how, said="Omarchy can't open the local model, so nothing was sent. Pick another agent."
        )
        self.launcher.uninstall("pi")
        self.refused(
            "add", path, *how, said="The local model isn't installed, so nothing was sent. Pick another agent."
        )

    def test_gone_while_its_files_were_copied(self):
        """Asked again as it opens: the first check passes, then the agent goes."""
        path = os.path.join(os.path.dirname(a_document()), "labs.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("synthetic-lipids.txt", "LDL 104 mg/dL\n")
        ctx = cli.Ctx(helpers.engine_env(self.home, env=self.env), "", "us")
        unpacked = verbs_add._send

        def gone_then_sent(*args, **kw):
            self.launcher.uninstall("claude")
            return unpacked(*args, **kw)

        with mock.patch.object(verbs_add, "_send", gone_then_sent):
            out, code = verbs_add.VERBS["add"](ctx, [path])
        self.assertEqual((code, out.get("error")), (1, GONE), out)
        self.assertFalse(os.path.exists(os.path.join(self.home, "request.json")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "unpacked")), os.listdir(self.home))


class TheLocalModelsDefaultTest(Named):
    """A default of Omarchy's local model opens the model it pins, looked up at launch too: the one pinned at
    Vitruvian's check goes by name, so one pinned a moment later, on another computer, gets nothing."""

    def setUp(self):
        super().setUp()
        self.launcher.default("local")
        self.launcher.install("pi")
        self.pin = os.path.join(self.launcher.dir, "local-model")
        self.env["VITRUVIAN_LOCAL_MODEL_FILE"] = self.pin

    def pinned(self, name):
        with open(self.pin, "w", encoding="utf-8") as f:
            f.write(name + "\n")

    def test_the_model_pinned(self):
        self.pinned(BIG)
        out, code = self.run_("add", a_document())
        self.pinned("another-computer/big")
        self.opens(out, code, who="local", name="the local model", model=BIG)

    def test_a_paired_computers(self):
        self.pinned("another-computer/big")
        out, code = self.run_("add", a_document())
        self.opens(out, code, who="local", name="the local model on another-computer", model="another-computer/big")

    def test_with_none_pinned_the_one_started_last(self):
        self.models.last(BIG)
        out, code = self.run_("add", a_document())
        self.pinned("another-computer/big")
        self.opens(out, code, who="local", name="the local model", model=BIG)

    def test_one_pinned_and_removed_since_is_the_one_started_last(self):
        self.pinned("gone-1b")
        self.models.last(BIG)
        out, code = self.run_("add", a_document())
        self.opens(out, code, who="local", name="the local model", model=BIG)

    def test_the_pin_is_read_once(self):
        """Another model pinned inside Vitruvian's own run, right after the first look: the launch names the first."""
        ctx = cli.Ctx(helpers.engine_env(self.home, env=self.env), "", "us")
        pins = iter((BIG, "another-computer/big", "another-computer/big", "another-computer/big"))
        with mock.patch.object(localmodel, "pinned", lambda _env: next(pins)):
            out, code = verbs_add.VERBS["add"](ctx, [a_document()])
        self.opens(out, code, who="local", name="the local model", model=BIG)

    def test_with_none_at_all_nothing_is_sent(self):
        before = tree(self.home)
        out, code = self.run_("add", a_document())
        self.assertEqual((code, out.get("error")), (1, NO_MODEL), out)
        self.assertEqual(tree(self.home), before)


class TheWordsTest(Named):
    """While an agent works, and after, the window names the one that was opened, whatever the default is by then."""

    def test_a_document_being_read(self):
        out, code = self.run_("add", a_document())
        self.assertEqual(code, 0, out)
        self.launcher.default("codex")
        self.assertEqual(self.card()["activity"]["text"], "Claude is reading synthetic-lipids.txt in a terminal window")

    def test_a_plan_being_written(self):
        self.home = plan_home()
        out, code = self.run_("coach")
        self.assertEqual(code, 0, out)
        self.launcher.default("codex")
        self.assertEqual(self.card()["activity"]["text"], "Claude is writing your plan in a terminal window")

    def test_a_plan_that_came_back(self):
        self.home, _ = passed_home()
        request = os.path.join(self.home, "request.json")
        at = os.stat(request)
        with open(request, encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual(kept.get("agent"), "claude", kept)
        os.utime(request, ns=(at.st_atime_ns, at.st_mtime_ns))
        self.launcher.default("codex")
        self.assertEqual(self.card()["coach"]["ready"], "Your plan is ready. You can close Claude's window.")

    def test_a_second_ask(self):
        self.home = a_home()
        env = {**self.env, **WINDOW}
        out, code = self.run_("ask", "--agent", "claude", env=env)
        self.assertEqual(code, 0, out)
        self.launcher.default("codex")
        out, code = self.run_("ask-confirm", env=env)
        self.assertTrue(out.get("error", "").startswith("Claude is already open for your questions."), out)

    def test_a_request_an_earlier_version_wrote_names_the_default(self):
        out, code = self.run_("add", a_document())
        self.assertEqual(code, 0, out)
        kept = self.request()
        kept.pop("agent", None)
        with open(os.path.join(self.home, "request.json"), "w", encoding="utf-8") as f:
            json.dump(kept, f)
        self.launcher.default("codex")
        self.assertEqual(self.card()["activity"]["text"], "Codex is reading synthetic-lipids.txt in a terminal window")


if __name__ == "__main__":
    main()
