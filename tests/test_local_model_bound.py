"""Round 75, #17946 (the marketplace review of 0.1.20): a question that names the local model names which model and the
computer that runs it, and its answer opens that one or nothing. Omarchy names the two in one id ("recipe" here,
"host/recipe" on a paired computer) and looked it up again at the answer: a pin changed while the question waited sent
the record, or a document, to another computer. Every path here asks, then the model or the computer changes: refused,
nothing read, written or opened, and the window told to ask again, about the one it is now. And every path answers,
then they change: the launch names the model and the computer it was answered about, so Omarchy looks nothing up.
Every run uses stand-ins (tests/standin_launcher.py, tests/standin_models.py); no model and no computer is asked."""

import itertools
import json
import os
import zipfile
from unittest import main, mock

import helpers
from test_agent_confirm import a_home, plan_home, tree
from test_agent_named import Named
from test_ask_launch import WINDOW
from test_lab_range_data import person
from test_local_reader import BIG, LIST, SMALL
from test_plan_answered import passed_home
from test_reader_named import a_document
from vitruvian import cli, localmodel, verbs_add, verbs_ask, verbs_coach

VERBS = {**verbs_add.VERBS, **verbs_ask.VERBS, **verbs_coach.VERBS}
CHANGED = "The local model changed since Vitruvian asked, so nothing was sent. Ask again."
HERE, THERE, ELSEWHERE = BIG, f"den/{BIG}", f"attic/{BIG}"
PLACES = {
    HERE: "the local model (Qwen3 30B) on this computer",
    SMALL: "the local model (Gemma 3 4B) on this computer",
    THERE: "the local model (Qwen3 30B) on den, a paired computer",
    ELSEWHERE: "the local model (Qwen3 30B) on attic, a paired computer",
}
# what a question was about, and what Omarchy opens by its answer: another model, or another computer
CHANGES = ((HERE, SMALL), (THERE, ELSEWHERE))
BETWEEN = ((HERE, THERE), (THERE, HERE))
GOES_HERE = "It runs on this computer, and nothing goes to a provider."
GOES_THERE = "All of it goes to that computer over your network, and nothing goes to a provider."


def a_zip():
    path = os.path.join(os.path.dirname(a_document()), "labs.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("synthetic-lipids.txt", "LDL 104 mg/dL\n")
    return path


class Bound(Named):
    # the reader chosen under Add a document, and the default agent
    reader, default = "agent", "claude"

    def setUp(self):
        super().setUp()
        self.launcher.default(self.default)
        self.home = self.a_person()
        self.pin_path = os.path.join(self.launcher.dir, "local-model")
        self.env["VITRUVIAN_LOCAL_MODEL_FILE"] = self.pin_path
        self.models.last(BIG)

    def a_person(self):
        """A record of their own for each case, with the reader chosen."""
        self.home = person()
        if self.reader == "local":
            self.choose("local")
        return self.home

    def pin(self, model):
        """The local model Omarchy opens, pinned as `omarchy default agent local` writes it."""
        with open(self.pin_path, "w", encoding="utf-8") as f:
            f.write(model + "\n")

    # ---- every path: (the question's whole sentence, the verb its answer runs)

    def _confirm(self, job, home, *flags):
        self.home = home
        out, code = self.run_(f"{job}-confirm", *flags)
        self.assertEqual(code, 0, out)
        confirm = out["confirm"]
        return confirm["text"], [job, *flags, *confirm.get("how", ["--agent", confirm["agent"]])]

    def ask(self):
        return self._confirm("ask", a_home())

    def plan(self):
        return self._confirm("coach", plan_home())

    def rewrite(self):
        return self._confirm("coach", passed_home()[0], "--rewrite")

    def one(self, path=None):
        path = path or a_document()
        asked = self.asked(path)
        return asked["text"], ["add", path, *asked["how"]]

    def a_zip(self):
        return self.one(a_zip())

    def several(self):
        paths = [a_document(), a_document("synthetic-visit.txt", "BP 118/76\n")]
        asked = self.asked(*paths)
        return asked["text"], ["add-many", *paths, *asked["how"]]

    def typed(self):
        out, code = self.run_("readers")
        self.assertEqual(code, 0, out)
        chosen = out["chosen"]
        return out["privacy"], ["add-text", "BP 128/82 this morning", *out["how"][chosen]]

    def memory(self):
        """Read anyway, on a computer short of memory: only a model on this computer is asked about."""
        self.models.free(7)
        _, verb = self.one()
        out, code = self.run_(*verb)
        ask = out.get("memory_ask") or {}
        self.assertEqual((code, ask.get("anyway")), (1, "Read anyway"), out)
        return ask["text"], [*verb[:2], *ask["anyway_how"]]

    def try_it(self):
        """Onboarding's Test it: its line names the agent it opens."""
        out, _ = self.run_("agent-step")
        return out.get("line", ""), ["agent-test", *out.get("how", [])]

    AGENT = ("ask", "plan", "rewrite", "one", "a_zip", "several", "typed", "try_it")
    READER = ("one", "a_zip", "several", "typed", "memory")

    def each(self, names, case, changes=CHANGES):
        """Each path asked about one model and computer, then `case` with the one Omarchy opens by its answer. A model
        on a paired computer is never short of this one's memory."""
        for name, (was, now) in itertools.product(names, changes):
            if name == "memory" and "/" in was:
                continue
            with self.subTest(path=name, was=was, now=now):
                self.models.free(64)
                self.home = self.a_person()
                self.launcher.forget()
                self.pin(was)
                said, verb = getattr(self, name)()
                case(name, was, now, said, verb)

    def answer(self, verb):
        return self.run_(*verb, env={**self.env, **WINDOW})

    def assert_sent_nowhere(self, out, code, before):
        self.assertEqual((code, out.get("error"), out.get("ask_again")), (1, CHANGED, True), out)
        self.assertNotIn("command", out)
        self.assertEqual((tree(self.home), self.launcher.opened()), (before, []))

    def changed_before(self, name, _was, now, _said, verb):
        self.pin(now)
        before = tree(self.home)
        self.assert_sent_nowhere(*self.answer(verb), before)
        # asked again, it names the one it is now, and its answer opens that one
        said, verb = getattr(self, name)()
        self.named(name, said, now)
        self.launched(*self.answer(verb), now)

    def changed_after(self, name, was, now, said, verb):
        self.named(name, said, was)
        self.launched(*self.answer(verb), was, now)

    def named(self, name, said, model):
        """The question names the model and its computer; Or type it's are in the paragraph and on its button."""
        if name == "memory":
            self.assertIn("Qwen3 30B" if model == BIG else "Gemma 3 4B", said)
        elif name != "typed":
            self.assertIn(PLACES[model], said)

    def launched(self, out, code, model, now=None):
        """It opens the model on the computer it was answered about, whatever Omarchy would look up by then."""
        self.assertEqual(code, 0, out)
        self.pin(now or ELSEWHERE)
        self.assertTrue(self.launcher.run(out.get("command")), out)
        self.assertEqual([(a, m) for a, m, _ in self.launcher.opened()], [("local", model)], out["command"])
        self.assertEqual(self.launcher.default_asked(), 0)


class TheDefaultAgentTest(Bound):
    """The default agent is the local model: every path that opens an agent."""

    default = "local"

    def test_changed_while_the_question_waits(self):
        self.each(self.AGENT, self.changed_before)

    def test_changed_after_the_answer(self):
        self.each(self.AGENT, self.changed_after)

    def test_from_this_computer_to_a_paired_one_and_back(self):
        self.each(("ask", "one"), self.changed_before, BETWEEN)


class TheLocalReaderTest(Bound):
    """Claude is the default agent and the local model is the reader chosen under Add a document."""

    reader = "local"

    def test_changed_while_the_question_waits(self):
        self.each(self.READER, self.changed_before)

    def test_changed_after_the_answer(self):
        self.each(self.READER, self.changed_after)

    def test_from_this_computer_to_a_paired_one_and_back(self):
        self.each(("one", "typed"), self.changed_before, BETWEEN)

    def test_the_question_still_open_is_asked_again(self):
        """The window asks add-ask-check when the pin's file changes, which the question says to watch."""
        for was, now in CHANGES + BETWEEN:
            with self.subTest(was=was, now=now):
                self.pin(was)
                asked = self.asked(a_document())
                self.assertIn(self.pin_path, asked["watch"])
                same, _ = self.run_("add-ask-check", *asked["how"])
                self.assertEqual((same.get("withdraw"), same.get("ask_again")), ("", False), same)
                self.pin(now)
                out, _ = self.run_("add-ask-check", *asked["how"])
                self.assertEqual((out.get("withdraw"), out.get("ask_again")), (CHANGED, True), out)


class ReadOnceTest(Bound):
    """The pin changes inside Vitruvian's own run, right after it was read: it is read once, so the words, the check,
    the request and the launch are all about the first one."""

    def once(self, verb, home=None):
        reads = []

        def changing(_env):
            reads.append(ELSEWHERE if reads else THERE)
            return reads[-1]

        env = helpers.engine_env(home or self.home, env={**self.env, **WINDOW})
        ctx = cli.Ctx(env, "", "us")
        with mock.patch.object(localmodel, "pinned", changing):
            out, code = VERBS[verb[0]](ctx, verb[1:])
        self.assertEqual(reads, [THERE], out)
        self.launched(out, code, THERE)
        return out

    def kept(self, name, _was, _now, _said, verb):
        self.once(verb)
        request = self.request({"ask": "ask.json", "try_it": "agent-test.json"}.get(name, "request.json"))
        self.assertEqual((request.get("agent"), request.get("local_model")), ("local", THERE))

    def test_the_default_agents(self):
        self.launcher.default("local")
        self.each(self.AGENT, self.kept, ((THERE, HERE),))

    def test_the_local_readers(self):
        self.reader = "local"
        self.each(("one", "a_zip", "several", "typed"), self.kept, ((THERE, HERE),))


class WhereItGoesTest(Bound):
    """The plain cases: the model on this computer, and on a paired one."""

    def test_ask_and_make_a_plan(self):
        self.launcher.default("local")
        for model, goes in ((HERE, GOES_HERE), (THERE, GOES_THERE)):
            self.pin(model)
            for path, start in ((self.ask, "Ask"), (self.plan, "Make a plan with"), (self.rewrite, "Make a plan with")):
                with self.subTest(model=model, path=path.__name__):
                    said, _ = path()
                    self.assertTrue(said.startswith(f"{start} {PLACES[model]}? It gets "), said)
                    self.assertTrue(said.endswith(goes), said)

    def test_a_local_read_says_where_it_goes(self):
        self.choose("local")
        self.pin(HERE)
        asked = self.asked(a_document())
        self.assertEqual(
            (asked["text"], asked["button"]),
            (
                f"Read synthetic-lipids.txt with {PLACES[HERE]}? It reads all of it here, and nothing leaves this "
                "computer.",
                "Read with Qwen3 30B on this computer",
            ),
        )
        self.pin(THERE)
        asked = self.asked(a_document())
        self.assertEqual(
            (asked["text"], asked["button"]),
            (
                f"Read synthetic-lipids.txt with {PLACES[THERE]}? It goes to that computer over your network, and "
                "nothing goes to a provider.",
                "Read with Qwen3 30B on den",
            ),
        )
        several = self.asked(a_document(), a_document("synthetic-visit.txt"))
        self.assertIn("They go to that computer over your network, and nothing goes to a provider.", several["text"])

    def test_add_names_the_files_its_words_follow(self):
        """Add a document's words name the model Omarchy pins: the window reads them again when it changes."""
        out, code = self.run_("readers")
        self.assertEqual(code, 0, out)
        self.assertIn(self.pin_path, out.get("watch", []), out)
        self.assertIn(self.launcher.env()["VITRUVIAN_AGENT_FILE"], out["watch"], out)

    def test_add_a_document_says_it_before_anything_is_sent(self):
        self.pin(THERE)
        out, _ = self.run_("readers")
        self.assertEqual(out["offer"]["choices"][1]["label"], "Local model (Qwen3 30B) on den")
        self.assertEqual(
            out["offer"]["note"],
            "The local model on den reads your documents there: each goes to that computer over your network, and "
            "nothing goes to a provider.",
        )
        self.assertTrue(out["privacy"].endswith("read it with the local model on den, a paired computer."), out)
        self.assertEqual(out["buttons"], {"agent": "Send to your agent", "local": "Read with Qwen3 30B on den"})
        self.launcher.default("local")
        for model, said in (
            (HERE, "The local model (Qwen3 30B) runs on this computer, and nothing goes to a provider."),
            (
                THERE,
                "The local model (Qwen3 30B) runs on den, a paired computer: what it reads goes there over your "
                "network, and nothing goes to a provider.",
            ),
        ):
            self.pin(model)
            out, _ = self.run_("readers")
            self.assertIn(said, out["privacy"])
            self.assertEqual(
                out["buttons"]["agent"], "Read with Qwen3 30B on " + ("den" if "/" in model else "this computer")
            )

    def test_no_words_about_a_paired_computer_claim_this_one(self):
        self.pin(THERE)
        self.choose("local")
        said = [self.asked(a_document())["text"], self.run_("readers")[0]["offer"]["note"]]
        self.launcher.default("local")
        said += [self.asked(a_document())["text"], self.run_("readers")[0]["privacy"], self.ask()[0], self.plan()[0]]
        for text in said:
            with self.subTest(text):
                self.assertNotIn("this computer", text)
                self.assertNotIn("leaves", text)
                self.assertIn("over your network", text)

    def test_a_paired_computers_memory_isnt_this_ones(self):
        """Short of memory here: a read there isn't asked about, nor watched, and there is nothing here to stop."""
        self.choose("local")
        self.pin(THERE)
        self.models.free(2)
        _, verb = self.one()
        out, code = self.answer(verb)
        self.launched(out, code, THERE)
        self.assertNotIn("watcher", out)
        self.assertIsNone(self.card()["local_model"])
        # nor once the read has ended, when a status lists that computer's model as running: it isn't this computer's
        # to stop
        rows = [*LIST, {"id": THERE, "kind": "text", "name": "Qwen3 30B", "installed": True, "ram_gib": 19.2}]
        with open(os.path.join(self.models.dir, "list.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f)
        self.models.start()
        self.assertTrue(localmodel.running({**self.env, "VITRUVIAN_DRY_LAUNCH": "1"}, THERE))
        stopped, code = self.run_("add-stop")
        self.assertEqual(code, 0, stopped)
        self.assertIsNone(self.card()["local_model"])

    def test_a_line_about_the_run_names_the_computer(self):
        self.choose("local")
        self.pin(THERE)
        _, verb = self.one()
        out, _ = self.answer(verb)
        self.assertEqual(out.get("agent_name"), "the local model on den")
        # whatever Omarchy opens by then
        self.pin(HERE)
        self.assertIn("Waiting for the local model on den's answer about ", self.card()["activity"]["text"])

    def test_test_its_line_names_both(self):
        self.launcher.default("local")
        for model in (HERE, THERE):
            with self.subTest(model=model):
                self.pin(model)
                out, code = self.run_("agent-step")
                self.assertEqual(code, 0, out)
                self.assertEqual(
                    (out["line"], out["how"]),
                    (
                        f"Yours is {PLACES[model]}, your Omarchy default. Vitruvian checks everything it writes.",
                        ["--agent", "local", "--local-model", model],
                    ),
                )
        # the card, which the bar reads all day, asks Omarchy nothing about it
        calls = os.path.join(self.models.dir, "calls.log")
        open(calls, "w", encoding="utf-8").close()
        self.assertEqual(self.card()["onboarding"].get("agent_how"), [])
        self.assertEqual(os.path.getsize(calls), 0)


class HowItIsNamedTest(Bound):
    def test_an_answer_about_the_local_model_names_its_model(self):
        """An answer with no model, as one from an earlier version's window, is refused: it can't say which."""
        self.launcher.default("local")
        path = a_document()
        for verb in (
            ["add", path, "--reader", "agent", "--agent", "local"],
            ["add", path, "--reader", "local"],
            ["add-text", "BP 128/82", "--reader", "local"],
            ["add-many", path, path, "--reader", "local"],
            ["coach", "--agent", "local"],
            ["ask", "--agent", "local"],
            ["agent-test", "--agent", "local"],
            ["add", path, "--reader", "agent", "--agent", "claude", "--local-model", BIG],
            ["coach", "--agent", "claude", "--local-model", BIG],
        ):
            with self.subTest(verb=verb[0], flags=verb[2:]):
                before = tree(self.home)
                out, code = self.answer(verb)
                self.assertNotEqual(code, 0, out)
                self.assertIn("usage: ", out.get("error", ""), out)
                self.assertEqual((tree(self.home), self.launcher.opened()), (before, []))

    def test_half_a_pair_names_nothing(self):
        """A pin of "den/" or "/recipe" is no model on any computer: the one started last opens, as with no pin."""
        self.launcher.default("local")
        for pin in ("den/", "/" + BIG, "/"):
            with self.subTest(pin=pin):
                self.pin(pin)
                self.assertEqual(self.asked(a_document())["how"][-1], BIG)

    def test_a_terminals_add_and_plan_open_one_read_once(self):
        """Typed with no flags, as no question was asked: the model and computer read then are named at launch."""
        self.launcher.default("local")
        self.pin(THERE)
        out, code = self.run_("add", a_document())
        self.launched(out, code, THERE)
        self.launcher.forget()
        self.pin(THERE)
        self.home = plan_home()
        out, code = self.run_("coach")
        self.launched(out, code, THERE)

    def test_a_local_model_gone_is_not_one_changed(self):
        """Nothing to ask again about: the line says it isn't set up, with the way on."""
        self.launcher.default("local")
        self.pin(HERE)
        _, verb = self.plan()
        os.remove(self.pin_path)
        os.remove(os.path.join(self.models.dir, "last"))
        before = tree(self.home)
        out, code = self.answer(verb)
        self.assert_sent_nowhere(out, code, before)
        again, code = self.run_("coach-confirm")
        self.assertEqual(code, 1, again)
        self.assertIn("The local model isn't set up on this computer, so nothing was sent.", again["error"])


if __name__ == "__main__":
    main()
