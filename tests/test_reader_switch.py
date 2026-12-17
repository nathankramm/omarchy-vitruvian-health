"""Round 73, #17946, in the real window: a drop's question names its reader, and that reader reads. The reviewer's case
is a file dropped with the local model chosen ("Read … with the local model? … nothing leaves this computer"), the
reader switched to the agent while the question is open, then the question's button: before, the document went to the
hosted agent. Now the switch withdraws the question with a line that says so, its button and Enter do nothing, no Add
runs and nothing is saved; and the same the other way round. Unswitched, the reader named reads. A change made outside
the window (a terminal's reader-set, another default agent) withdraws it too. Offscreen, through
tools/journey-bench.sh, with the local model's stand-ins; nothing is launched."""

import json
import os
import shutil
import tempfile
import unittest

import helpers
from test_lab_range_data import person
from test_local_reader import BIG, LIST, Models, choose_local
from test_seamless import HAS_SHELL, NEEDS, journey

CHANGED = "You changed the reader, so nothing was read. Add it again."
AGENT_CHANGED = "Your default agent changed, so nothing was read. Add it again."

OPEN = """
        { wait: "Read documents with:" },
        function () { panel.dropped([%(path)s]); },
        { until: function () { var b = rig.byName("drop-ask-go"); return b !== null && rig.shownChain(b); } },
        function () {
            rig.memo.go = rig.byName("drop-ask-go");
            rig.say("asked", panel.dropAsk.text);
            rig.say("named", panel.dropAsk.reader);
        },
"""
# the question's button pressed after the switch, as a press landing in the same frame would, and its key
PRESS = """
        function () {
            rig.say("withdrawn", rig.byName("drop-ask") === null);
            rig.say("line", panel.result ? panel.result.text : "");
            rig.memo.go.clicked();
            rig.enter();
        }, 1500,
"""
AFTER = """
        function () {
            var n = 0;
            ["add", "add-many", "add-text"].forEach(function (v) { n += rig.verbs(v); });
            rig.say("adds", n);
            // the request any reader was sent, on one line
            var req = rig.reader(rig.data() + "/request.json").text();
            rig.say("request", req === "" ? "" : JSON.stringify(JSON.parse(req)));
            rig.say("still", panel.dropAsk !== null);
            rig.say("view", panel.view);
            rig.say("said", panel.result ? panel.result.text : "");
        },
"""


def switch_to(reader):
    return f"""
        function () {{ rig.clickItem(rig.byName("reader-{reader}")); }},
        {{ until: function () {{ return rig.byName("reader-{reader}").selected === true; }} }},
"""


def outside(argv):
    """A change made elsewhere while the question waits (each run's data folder is the window's copy, the bench's
    VITRUVIAN_HOME), then the line in its place."""
    return f"""
        function () {{ rig.run({json.dumps(argv)}); }},
        {{ until: function () {{ return rig.byName("drop-ask") === null; }}, timeout: 20000 }},
"""


GO = 'function () { rig.clickItem(rig.memo.go); }, { until: function () { return panel.view === "records"; } },'


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ReaderSwitchTest(unittest.TestCase):
    def setUp(self):
        self.models = Models(self)
        self.downloads = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self.addCleanup(shutil.rmtree, self.downloads)
        self.path = helpers.write_pdf(os.path.join(self.downloads, "synthetic-lipids.pdf"))

    def walk(self, home, steps, env=None):
        full = {**self.models.env(), "VITRUVIAN_DOWNLOADS": self.downloads, **(env or {})}
        m = journey(home, "add", OPEN % {"path": json.dumps(self.path)} + steps + AFTER, env=full)
        self.assertNotIn("miss", m)
        return m

    def assert_nothing_read(self, m, line=CHANGED):
        """Withdrawn, said, and nothing ran: no Add, no request for any reader, nothing saved."""
        self.assertEqual((m["withdrawn"], m["line"]), ("true", line), m)
        self.assertEqual((m["adds"], m["request"], m["still"], m["view"]), ("0", "", "false", "add"), m)
        self.assertEqual(m["saved_count"], "0", m)
        self.assertFalse([o for o in m["opened"] if "omarchy-agent" in o], m["opened"])

    def test_the_reviewers_case_local_then_the_agent(self):
        home = person()
        choose_local(home, self.models)
        m = self.walk(home, switch_to("agent") + PRESS)
        self.assertTrue(m["asked"].startswith("Read synthetic-lipids.pdf with the local model (Qwen3 30B) on "), m)
        self.assert_nothing_read(m)
        self.assertEqual(m["named"], "local")

    def test_the_other_way_the_agent_then_local(self):
        m = self.walk(person(), switch_to("local") + PRESS)
        self.assertTrue(m["asked"].startswith("Send synthetic-lipids.pdf to Claude?"), m)
        self.assert_nothing_read(m)

    def test_unswitched_the_local_model_reads_it(self):
        home = person()
        choose_local(home, self.models)
        m = self.walk(home, GO)
        self.assertEqual((m["adds"], m["view"]), ("1", "records"), m)
        self.assertEqual(json.loads(m["request"]).get("local", {}).get("recipe"), BIG, m)
        self.assertTrue(m["said"].startswith("Sent to the local model in a terminal."), m)

    def test_unswitched_the_agent_reads_it(self):
        m = self.walk(person(), GO)
        self.assertEqual((m["adds"], m["view"]), ("1", "records"), m)
        self.assertNotIn("local", json.loads(m["request"]), m)
        self.assertTrue(m["said"].startswith("Sent to Claude in a terminal."), m)

    def test_a_reader_chosen_in_a_terminal(self):
        home = person()
        choose_local(home, self.models)
        m = self.walk(
            home, outside([os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian"), "reader-set", "agent"]) + PRESS
        )
        self.assert_nothing_read(m)

    def test_another_default_agent(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        agent = os.path.join(folder, "agent")
        with open(agent, "w", encoding="utf-8") as f:
            f.write("claude\n")
        swap = f"printf 'codex\\n' > {agent}.new && mv {agent}.new {agent}"
        m = self.walk(person(), outside(["/bin/sh", "-c", swap]) + PRESS, env={"VITRUVIAN_AGENT_FILE": agent})
        self.assert_nothing_read(m, AGENT_CHANGED)

    def test_the_next_question_takes_the_line_s_place(self):
        """Round 73's own pictures: the line stayed under the next file's question, which the switch didn't touch."""
        again = OPEN % {"path": json.dumps(self.path)}
        m = self.walk(person(), switch_to("local") + PRESS + again + LINE)
        self.assertTrue(m["asked"].startswith("Read synthetic-lipids.pdf with the local model (Qwen3 30B) on "), m)
        self.assertEqual((m["still"], m["line_after"]), ("true", ""), m)

    def test_the_local_model_gone_says_so_and_asks_nothing(self):
        """The local model chosen, then removed: no question for a reader that can't read; the line says why."""
        home = person()
        choose_local(home, self.models)
        gone = Models(self, rows=[r for r in LIST if r["kind"] != "text"])
        steps = f"""
        {{ wait: "Or type it" }},
        function () {{ panel.dropped([{json.dumps(self.path)}]); }},
        {{ until: function () {{ return panel.resultFor("add", "drop") !== ""; }} }},
        function () {{ rig.say("line", panel.resultFor("add", "drop")); rig.say("asked", panel.dropAsk !== null); }},
"""
        full = {**gone.env(), "VITRUVIAN_DOWNLOADS": self.downloads}
        m = journey(home, "add", steps, env=full)
        self.assertTrue(m.get("line", "").startswith("The local model isn't set up any more"), m)
        self.assertEqual(m.get("asked"), "false", m)


# the line Add's drop slot shows once the next question is open
LINE = """
        function () { rig.say("line_after", panel.resultFor("add", "drop")); },
"""


if __name__ == "__main__":
    unittest.main()
