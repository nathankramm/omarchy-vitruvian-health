"""Round 75, #17946 (the marketplace review of 0.1.20), in the real window: every question about the local model names
the model and the computer that runs it, and one that changed while the question waited gets nothing: the window says so
and asks again, about the one it is now. Asked again, a question takes a click alone: the Enter that was on its way to
the last one opens nothing. Offscreen, through tools/journey-bench.sh, with stand-ins for Omarchy's launcher, its local
models and its pin; nothing is launched, and no paired computer is asked."""

import json
import os
import tempfile
import unittest

import helpers
from standin_launcher import Launcher
from test_lab_range_data import person
from test_local_reader import BIG, Models, choose_local
from test_seamless import HAS_SHELL, NEEDS, journey, sample, without_plans

CHANGED = "The local model changed since Vitruvian asked, so nothing was sent. Ask again."
HERE, THERE = BIG, f"den/{BIG}"
ON_HERE = "the local model (Qwen3 30B) on this computer?"
ON_THERE = "the local model (Qwen3 30B) on den, a paired computer?"


def shown(name, words):
    """Waits for a prompt whose sentence holds these words."""
    return f"""
        {{ until: function () {{
            var b = rig.byName("{name}");
            return b !== null && rig.shownChain(b) && b.text.indexOf({json.dumps(words)}) >= 0;
        }}, timeout: 20000 }},
"""


def say(key, prompt="agent-confirm", verb="ask", request="ask.json"):
    """What the window shows, how often the verb ran, and the model any request was made for."""
    return f"""
        function () {{
            var b = rig.byName("{prompt}");
            var go = rig.byName("{prompt}-go");
            var req = rig.reader(rig.data() + "/{request}").text();
            rig.say("{key}", JSON.stringify({{
                "asks": b !== null && rig.shownChain(b) ? b.text : "",
                "go_ahead": go !== null && rig.shownChain(go) && go.selected,
                "notice": panel.notice,
                "ran": rig.verbs("{verb}"),
                "sent": req === "" ? "" : JSON.parse(req).local_model
            }}));
        }},
"""


def press(name):
    return f'function () {{ rig.clickItem(rig.byName("{name}")); }},'


ENTER = "function () { rig.enter(); }, 800,"
PLAN = {"verb": "coach", "request": "request.json"}
DROP = {"prompt": "drop-ask", "verb": "add", "request": "request.json"}


@unittest.skipUnless(HAS_SHELL, NEEDS)
class Window(unittest.TestCase):
    default = "local"

    def setUp(self):
        self.models = Models(self)
        self.launcher = Launcher(default=self.default, agents=("claude", "pi"))
        self.pin_path = os.path.join(self.launcher.dir, "local-model")
        self.env = {**self.models.env(), **self.launcher.env(), "VITRUVIAN_LOCAL_MODEL_FILE": self.pin_path}
        self.models.last(BIG)
        self.pin(HERE)

    def pin(self, model):
        with open(self.pin_path, "w", encoding="utf-8") as f:
            f.write(model + "\n")

    def repin(self, model):
        """Another model or computer pinned while the window is open, as Omarchy writes it."""
        swap = f"echo {model} >'{self.pin_path}.new' && mv '{self.pin_path}.new' '{self.pin_path}'"
        return f'function () {{ rig.run(["/bin/sh", "-c", {json.dumps(swap)}]); }}, 600,'

    def walk(self, home, view, steps, **env):
        m = journey(home, view, steps, env={**self.env, **env})
        self.assertNotIn("miss", m)
        return {k: json.loads(v) if v.startswith("{") else v for k, v in m.items() if k != "opened"}

    def assert_asked_again(self, said, first):
        """Nothing was sent: the line says so, over a question about the one it is now, with no default. Several
        files name it on each file's line (round 78)."""
        self.assertEqual((said["notice"], said["sent"]), (CHANGED, first["sent"]), said)
        self.assertIn(ON_THERE.rstrip("?"), said["asks"])
        self.assertFalse(said["go_ahead"], said)


class AnswerTest(Window):
    def asks_again(self, home, view, click, what):
        steps = (
            "2000,"
            + click
            + shown("agent-confirm", ON_HERE)
            + say("first", **what)
            + self.repin(THERE)
            + press("agent-confirm-go")
            + shown("agent-confirm", ON_THERE)
            + say("again", **what)
            + ENTER
            + say("entered", **what)
            + press("agent-confirm-go")
            + '{ until: function () { return rig.byName("agent-confirm") === null; } }, 1500,'
            + say("opened_it", **what)
        )
        m = self.walk(home, view, steps)
        first, again, entered, opened = (m[k] for k in ("first", "again", "entered", "opened_it"))
        self.assertTrue(first["go_ahead"], first)
        self.assert_asked_again(again, first)
        # Enter opens nothing there, and the question still waits
        self.assertEqual((entered["ran"], entered["asks"]), (again["ran"], again["asks"]), m)
        self.assertEqual((opened["ran"], opened["sent"]), (again["ran"] + 1, THERE), m)
        self.assertNotEqual(opened["notice"], CHANGED)
        return opened

    def test_ask_your_agent(self):
        opened = self.asks_again(
            sample(), "health", 'function () { rig.click("Ask your agent", true); },', {"verb": "ask"}
        )
        self.assertEqual(
            opened["notice"], "The local model on den is open in a terminal with your record. Ask it anything there."
        )

    def test_make_a_plan(self):
        self.asks_again(without_plans(sample()), "plan", "function () { panel.coach(); },", PLAN)

    def test_rewrite_plan(self):
        self.asks_again(sample(), "plan", 'function () { panel.coach(false, "", true); },', PLAN)

    def test_esc_leaves_nothing_behind(self):
        """The question asked again goes with its line, and nothing was sent."""
        steps = (
            '2000, function () { rig.click("Ask your agent", true); },'
            + shown("agent-confirm", ON_HERE)
            + self.repin(THERE)
            + press("agent-confirm-go")
            + shown("agent-confirm", ON_THERE)
            + "function () { rig.esc(); }, 800,"
            + say("left")
        )
        left = self.walk(sample(), "health", steps)["left"]
        self.assertEqual((left["asks"], left["notice"], left["sent"]), ("", "", ""), left)


class DropTest(Window):
    default = "claude"

    def setUp(self):
        super().setUp()
        self.home = person()
        choose_local(self.home, self.models)
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self.paths = [helpers.write_pdf(os.path.join(folder, f"synthetic-{n}.pdf")) for n in ("lipids", "visit")]

    def drop(self, paths):
        return f'{{ wait: "Read documents with:" }}, function () {{ panel.dropped({json.dumps(paths)}); }},'

    def reads(self, m, key="read"):
        self.assertEqual(m[key]["sent"], THERE, m)

    def test_changed_while_it_waits_it_is_asked_again_at_once(self):
        steps = (
            self.drop(self.paths[:1])
            + shown("drop-ask", "Read synthetic-lipids.pdf with " + ON_HERE)
            + say("first", **DROP)
            + self.repin(THERE)
            + shown("drop-ask", "Read synthetic-lipids.pdf with " + ON_THERE)
            + say("again", **DROP)
            + ENTER
            + say("entered", **DROP)
            + press("drop-ask-go")
            + '{ until: function () { return panel.view === "records"; } }, 800,'
            + say("read", **DROP)
        )
        m = self.walk(self.home, "add", steps)
        self.assert_asked_again(m["again"], m["first"])
        self.assertIn("It goes to that computer over your network, and nothing goes to a provider.", m["again"]["asks"])
        self.assertEqual((m["again"]["ran"], m["entered"]["ran"]), (0, 0), m)
        self.reads(m)
        self.assertEqual(m["read"]["notice"], "")

    def test_changed_as_it_is_answered_several_files_are_asked_about_again(self):
        """No pin to watch at first (the model started last reads): the answer itself is refused."""
        os.remove(self.pin_path)
        several = {**DROP, "verb": "add-many"}
        steps = (
            self.drop(self.paths)
            + shown(
                "drop-ask", "Add 2 files? synthetic-lipids.pdf: read by the local model (Qwen3 30B) on this computer;"
            )
            + say("first", **several)
            + "function () { panel.askWatch = []; }, 300,"
            + self.repin(THERE)
            + press("drop-ask-go")
            + shown("drop-ask", "synthetic-lipids.pdf: read by the local model (Qwen3 30B) on den, a paired computer;")
            + say("again", **several)
            + press("drop-ask-go")
            + '{ until: function () { return panel.view === "records"; } }, 800,'
            + say("read", **several)
        )
        m = self.walk(self.home, "add", steps)
        self.assert_asked_again(m["again"], m["first"])
        self.assertEqual(m["again"]["ran"], 1, m)
        self.reads(m)

    def test_the_memory_question_is_asked_again_as_the_first(self):
        """Short of memory here, then a paired computer's model: its question, whose memory isn't this one's."""
        self.models.free(7)
        memory = {**DROP, "prompt": "memory-ask"}
        steps = (
            self.drop(self.paths[:1])
            + shown("drop-ask", ON_HERE)
            + say("first", **DROP)
            + press("drop-ask-go")
            + shown("memory-ask", "Qwen3 30B")
            + say("memory", **memory)
            + self.repin(THERE)
            + shown("drop-ask", ON_THERE)
            + say("again", **DROP)
            + say("gone", **memory)
        )
        m = self.walk(self.home, "add", steps)
        self.assert_asked_again(m["again"], m["first"])
        self.assertEqual(m["gone"]["asks"], "", m)

    def test_the_page_follows_the_pin(self):
        """Round 75's own pictures: a question asked again named this computer over a page that still said den. The
        choice, its note, the paragraph and Or type it's button follow the pin as it changes, with no click."""
        words = """
        function () {
            var text = function (start) {
                var it = rig.find(function (t) { return typeof t.text === "string" && t.text.indexOf(start) === 0; });
                return it === null ? "" : it.text;
            };
            rig.say("KEY", JSON.stringify({
                "choice": rig.byName("reader-local").text,
                "button": rig.byName("add-send").text,
                "note": text("The local model "),
                "privacy": text("Vitruvian asks for no name")
            }));
        },
"""
        steps = (
            '{ wait: "Read documents with:" }, 800,'
            + words.replace("KEY", "here")
            + self.repin(THERE)
            + '{ until: function () { return rig.byName("add-send").text.indexOf("on den") >= 0; }, timeout: 20000 },'
            + words.replace("KEY", "there")
        )
        m = self.walk(self.home, "add", steps)
        here, there = m["here"], m["there"]
        self.assertEqual(
            (here["choice"], here["button"]),
            ("Local model (Qwen3 30B) on this computer", "Read with Qwen3 30B on this computer"),
            m,
        )
        self.assertTrue(here["privacy"].endswith("or read it with the local model on this computer."), m)
        self.assertEqual(
            (there["choice"], there["button"]), ("Local model (Qwen3 30B) on den", "Read with Qwen3 30B on den"), m
        )
        self.assertTrue(there["note"].startswith("The local model on den reads your documents there"), m)
        self.assertTrue(there["privacy"].endswith("or read it with the local model on den, a paired computer."), m)

    def test_or_type_it_keeps_the_words_and_names_the_new_one(self):
        """A change that lands as it is pressed, before the page reads the pin again, is refused itself."""
        button = 'var b = rig.byName("add-send");'
        steps = (
            f'{{ wait: "Read documents with:" }}, function () {{ {button} rig.say("first", b.text); }},'
            + 'function () { rig.memo.box = rig.find(function (it) { return it.placeholder === "e.g. BP 128/82 this '
            + 'morning"; }); rig.memo.box.text = "BP 128/82 this morning"; },'
            + "function () { panel.readersWatch = []; }, 300,"
            + self.repin(THERE)
            + press("add-send")
            + f'{{ until: function () {{ {button} return b.text.indexOf("den") >= 0; }} }},'
            + f'function () {{ {button} rig.say("then", b.text); rig.say("kept", rig.memo.box.text);'
            + ' rig.say("line", panel.resultFor("add", "typed")); rig.say("ran", rig.verbs("add-text")); },'
            + say("refused", **DROP)
            + press("add-send")
            + '{ until: function () { return panel.view === "records"; } }, 800,'
            + say("read", **DROP)
        )
        m = self.walk(self.home, "add", steps)
        self.assertEqual(
            (m["first"], m["then"]), ("Read with Qwen3 30B on this computer", "Read with Qwen3 30B on den"), m
        )
        self.assertEqual((m["kept"], m["line"], m["ran"]), ("BP 128/82 this morning", CHANGED, "1"), m)
        self.assertEqual(m["refused"]["sent"], "", m)
        self.reads(m)


LINE = 'rig.byName("onboarding-agent-line").text'
TEST = {"verb": "agent-test", "request": "agent-test.json"}
AT_STEP = (
    '2000, function () { panel.onboardingStep = "agent"; },'
    f'{{ until: function () {{ return {LINE}.indexOf("on this computer") >= 0; }} }},'
    f'function () {{ rig.say("first", {LINE}); }},'
)
NAMES_IT = f"""
        {{ until: function () {{ return {LINE}.indexOf("on den") >= 0; }} }},
        function () {{ rig.say("then", {LINE}); rig.say("why", panel.resultFor("onboarding", "agent")); }},
"""
TESTS_IT = (
    press("onboarding-test-agent")
    + '{ until: function () { return rig.byName("onboarding-test-agent").text !== "Test it"; } },'
    + 'function () { rig.say("testing", rig.byName("onboarding-test-agent").text); },'
    + say("tested", **TEST)
)


class TestItTest(Window):
    """Onboarding's Test it: its line names the model and computer it opens, and it opens no other."""

    def assert_opens_the_one_named(self, m):
        self.assertTrue(m["first"].startswith("Yours is the local model (Qwen3 30B) on this computer, your "), m)
        self.assertTrue(m["then"].startswith("Yours is the local model (Qwen3 30B) on den, a paired computer, "), m)
        self.assertEqual((m["testing"], m["tested"]["sent"]), ("Testing the local model on den\u2026", THERE), m)

    def test_changed_as_it_is_pressed(self):
        """A press that lands before the line changes is refused itself, and the line names the one it is now."""
        unwatched = """
        function () {
            var step = rig.find(function (it) { return it.localStep !== undefined; });
            step.localStep = Object.assign({}, step.localStep, { watch: "" });
        }, 300,
"""
        refused = press("onboarding-test-agent") + NAMES_IT + say("refused", **TEST)
        steps = AT_STEP + unwatched + self.repin(THERE) + refused + TESTS_IT
        m = self.walk(sample(), "onboarding", steps)
        self.assertEqual((m["why"], m["refused"]["sent"]), (CHANGED, ""), m)
        self.assert_opens_the_one_named(m)

    def test_its_line_follows_the_pin(self):
        m = self.walk(sample(), "onboarding", AT_STEP + self.repin(THERE) + NAMES_IT + TESTS_IT)
        self.assertEqual((m["why"], m["tested"]["ran"]), ("", 1), m)
        self.assert_opens_the_one_named(m)

    def test_a_step_left_open_asks_once(self):
        """Each verb the window runs reads the card again, so a step that asked with each card never stopped asking."""
        count = 'function () { rig.say("KEY", rig.verbs("agent-step")); },'
        steps = AT_STEP + count.replace("KEY", "soon") + "{ ms: 6000 }," + count.replace("KEY", "later")
        m = self.walk(sample(), "onboarding", steps)
        self.assertEqual((m["soon"], m["later"]), ("1", "1"), m)


if __name__ == "__main__":
    unittest.main()
