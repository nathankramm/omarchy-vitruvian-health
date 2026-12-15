"""Round 73, #17946 (the marketplace review of 0.1.17): a question that names a reader before a document is read carries
that reader to its answer. `add-ask` says which reader it named and the flags its answer passes; `add`, `add-many` and
`add-text` read with the one named, and refuse, reading nothing, when the reader chosen or the default agent changed
since. Before, the answer read with whatever was chosen at that moment, so a document the question said stays on this
computer could go to a hosted agent. Every run uses the stand-ins of tests/standin_models.py; nothing is launched."""

import hashlib
import os
import shutil
import tempfile
import unittest

import helpers
from test_apple_any_layout import export_xml, zip_of
from test_lab_range_data import person
from test_local_reader import LIST, LOCAL_LAUNCH, Models

CHANGED = "You changed the reader, so nothing was read. Add it again."
AGENT_CHANGED = "Your default agent changed, so nothing was read. Add it again."
GONE = (
    "The local model isn't set up on this computer any more, so nothing was sent. Set it up again, or choose Claude "
    "under Read documents with."
)
AGENT_LAUNCH = 'exec omarchy-agent-prompt "$1"'
LOCAL = ["--reader", "local"]
CLAUDE = ["--reader", "agent", "--agent", "claude"]


def a_document(name="synthetic-lipids.txt", text="LDL 104 mg/dL\n"):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def tree(home):
    """{each file's place in the record: its content's sha256}: what a refused answer must leave as it was."""
    out = {}
    for parent, _dirs, names in os.walk(home):
        for name in names:
            path = os.path.join(parent, name)
            with open(path, "rb") as f:
                out[os.path.relpath(path, home)] = hashlib.sha256(f.read()).hexdigest()
    return out


def agent_file(name):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "agent")
    with open(path, "w", encoding="utf-8") as f:
        f.write(name + "\n")
    return path


class Reading(unittest.TestCase):
    """A person with the local model offered, its stand-ins in scratch."""

    def setUp(self):
        self.home, self.models = person(), Models(self)
        self.env = self.models.env()

    def run_(self, *args, env=None):
        return helpers.run(self.home, *args, env=env or self.env)

    def choose(self, reader):
        out, code = self.run_("reader-set", reader)
        self.assertEqual(code, 0, out)

    def asked(self, *paths):
        out, code = self.run_("add-ask", *paths)
        self.assertEqual(code, 0, out)
        self.assertIn("how", out, out)
        return out

    def assert_nothing_read(self, out, code, before, said=CHANGED):
        """Refused in the words that say why; nothing launched, nothing copied, written or saved."""
        self.assertEqual((code, out.get("error")), (1, said), out)
        self.assertNotIn("command", out)
        self.assertEqual(tree(self.home), before)
        self.assertFalse(os.path.exists(os.path.join(self.home, "request.json")))


class TheQuestionNamesItsReaderTest(Reading):
    def test_a_local_question(self):
        self.choose("local")
        out = self.asked(a_document())
        self.assertEqual((out["reader"], out["how"], out.get("changed")), ("local", LOCAL, CHANGED))
        self.assertTrue(out["text"].startswith("Read synthetic-lipids.txt with the local model?"), out)

    def test_a_hosted_question_names_its_agent(self):
        out = self.asked(a_document())
        self.assertEqual((out["reader"], out["how"]), ("agent", CLAUDE))
        self.assertTrue(out["text"].startswith("Send synthetic-lipids.txt to Claude?"), out)

    def test_an_export_names_vitruvian_itself(self):
        self.choose("local")
        out = self.asked(zip_of({"apple_health_export/export.xml": export_xml()}))
        self.assertEqual((out["kind"], out["reader"], out["how"]), ("import", "import", ["--reader", "import"]))

    def test_what_can_change_it_is_watched(self):
        out = self.asked(a_document())
        watched = [os.path.join(self.home, "preferences.json"), helpers.engine_env(self.home)["VITRUVIAN_AGENT_FILE"]]
        self.assertEqual(out.get("watch"), watched)


class TheNamedReaderReadsTest(Reading):
    def test_the_local_model_reads_what_its_question_named(self):
        self.choose("local")
        path = a_document()
        out, code = self.run_("add", path, *self.asked(path)["how"])
        self.assertEqual(code, 0, out)
        self.assertIn(LOCAL_LAUNCH, out["command"])
        self.assertEqual(out.get("reader"), "local")

    def test_the_agent_reads_what_its_question_named(self):
        path = a_document()
        out, code = self.run_("add", path, *self.asked(path)["how"])
        self.assertEqual(code, 0, out)
        self.assertIn(AGENT_LAUNCH, out["command"])
        self.assertNotIn(LOCAL_LAUNCH, out["command"])


class AReaderChosenSinceTest(Reading):
    """The reviewer's case, and the other way round: the reader changed while the question was open."""

    def test_local_then_the_agent_reads_nothing(self):
        self.choose("local")
        path = a_document()
        how = self.asked(path)["how"]
        self.choose("agent")
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add", path, *how), before)

    def test_the_agent_then_local_reads_nothing(self):
        path = a_document()
        how = self.asked(path)["how"]
        self.choose("local")
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add", path, *how), before)

    def test_several_files_read_nothing(self):
        self.choose("local")
        paths = [a_document(), a_document("synthetic-a1c.txt", "HbA1c 5.4 %\n")]
        how = self.asked(*paths)["how"]
        self.choose("agent")
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add-many", *paths, *how), before)

    def test_another_default_agent_reads_nothing(self):
        path = a_document()
        how = self.asked(path)["how"]
        before = tree(self.home)
        out, code = self.run_("add", path, *how, env={**self.env, "VITRUVIAN_AGENT_FILE": agent_file("codex")})
        self.assert_nothing_read(out, code, before, AGENT_CHANGED)

    def test_or_type_it_passes_the_reader_its_button_names(self):
        self.choose("local")
        out, code = self.run_("readers")
        self.assertEqual(out.get("how"), {"agent": CLAUDE, "local": LOCAL})
        self.choose("agent")
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add-text", "LDL 104 mg/dL today", *LOCAL), before)


class TheLocalModelGoneTest(Reading):
    """The local model chosen, then removed: a drop says so and asks nothing, and Or type it names the reader chosen,
    refused in the words that say why. Before, the drop asked "Send … to Claude?", and its answer, like Or type it's,
    was refused as a reader changed, which nobody did (round 73's own audit of these paths)."""

    def setUp(self):
        super().setUp()
        self.choose("local")
        self.gone = Models(self, rows=[r for r in LIST if r["kind"] != "text"]).env()

    def test_a_drop_says_so_and_asks_nothing(self):
        path = a_document()
        before = tree(self.home)
        out, code = self.run_("add-ask", path, env=self.gone)
        self.assertEqual((code, out.get("error"), out.get("reader")), (1, GONE, None), out)
        self.assertEqual(tree(self.home), before)

    def test_or_type_it_names_the_reader_chosen_and_says_so(self):
        out, code = self.run_("readers", env=self.gone)
        self.assertEqual((code, out.get("offer"), out.get("chosen")), (0, None, "local"), out)
        flags = (out.get("how") or {}).get(out.get("chosen"), [])
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add-text", "LDL 104 mg/dL today", *flags, env=self.gone), before, GONE)


class TheMemoryQuestionTest(Reading):
    def setUp(self):
        super().setUp()
        self.choose("local")
        self.models.free(9.4)
        self.path = a_document()
        out, code = self.run_("add", self.path, *self.asked(self.path)["how"])
        self.assertEqual(code, 1, out)
        self.memory = out.get("memory_ask") or {}
        self.assertIn("other_how", self.memory, out)

    def test_its_other_answer_reads_with_the_agent_it_names(self):
        out, code = self.run_("add", self.path, *self.memory["other_how"])
        self.assertEqual(code, 0, out)
        self.assertIn(AGENT_LAUNCH, out["command"])

    def test_read_anyway_after_a_switch_reads_nothing(self):
        self.choose("agent")
        before = tree(self.home)
        self.assert_nothing_read(*self.run_("add", self.path, *self.memory["anyway_how"]), before)

    def test_its_other_answer_after_another_default_agent_reads_nothing(self):
        before = tree(self.home)
        env = {**self.env, "VITRUVIAN_AGENT_FILE": agent_file("codex")}
        out, code = self.run_("add", self.path, *self.memory["other_how"], env=env)
        self.assert_nothing_read(out, code, before, AGENT_CHANGED)


class AnExportQuestionTest(Reading):
    def test_a_zip_no_longer_an_export_reads_nothing(self):
        path = zip_of({"apple_health_export/export.xml": export_xml()})
        how = self.asked(path)["how"]
        replaced = zip_of({"notes/synthetic-lipids.txt": b"LDL 104 mg/dL\n"})
        shutil.copyfile(replaced, path)
        before = tree(self.home)
        said = f"{os.path.basename(path)} changed since Vitruvian asked and isn't an export now, so nothing was read."
        said += " Add it again."
        self.assert_nothing_read(*self.run_("add", path, *how), before, said)
        self.assertFalse(os.path.exists(os.path.join(self.home, "status.json")))

    def test_an_export_still_imports(self):
        path = zip_of({"apple_health_export/export.xml": export_xml()})
        out, code = self.run_("add", path, *self.asked(path)["how"])
        self.assertEqual((code, out.get("kind")), (0, "import"), out)


class StillAskedTest(Reading):
    """add-ask-check: the window asks it when the reader chosen or the default agent changes while a question waits."""

    def check(self, how, env=None):
        out, code = self.run_("add-ask-check", *how, env=env)
        self.assertEqual(code, 0, out)
        return out["withdraw"]

    def test_unchanged(self):
        self.assertEqual(self.check(CLAUDE), "")

    def test_a_reader_chosen_since(self):
        self.choose("local")
        self.assertEqual((self.check(CLAUDE), self.check(LOCAL)), (CHANGED, ""))

    def test_another_default_agent(self):
        codex = {**self.env, "VITRUVIAN_AGENT_FILE": agent_file("codex")}
        self.assertEqual(self.check(CLAUDE, env=codex), AGENT_CHANGED)

    def test_an_export_question_never_changes_by_these(self):
        self.choose("local")
        self.assertEqual(self.check(["--reader", "import"]), "")


class FlagsNoQuestionPassesTest(Reading):
    def test_each_is_refused_and_reads_nothing(self):
        path = a_document()
        for flags in (
            ["--reader", "agent"],
            ["--agent", "claude"],
            ["--reader", "elsewhere"],
            ["--reader", "local", "--instead"],
            ["--reader", "agent", "--agent", "claude", "--anyway"],
        ):
            with self.subTest(flags=flags):
                before = tree(self.home)
                out, code = self.run_("add", path, *flags)
                self.assertEqual(code, 1, out)
                self.assertTrue(out.get("error", "").startswith("usage: add "), out)
                self.assertEqual(tree(self.home), before)

    def test_typed_text_never_names_an_export(self):
        out, code = self.run_("add-text", "LDL 104 mg/dL today", "--reader", "import")
        self.assertTrue((code, out.get("error", "")[:15]) == (1, "usage: add-text"), out)

    def test_typed_text_that_reads_as_a_flag_is_text(self):
        self.choose("local")
        out, code = self.run_("add-text", "--reader", *LOCAL)
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
