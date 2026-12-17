"""Round 74, #17946: no path in Vitruvian opens an agent by looking the default up. The only launcher it runs is
Omarchy's omarchy-agent, always with --agent and a name; omarchy-agent-prompt and omarchy-agent with no name read the
default agent as they open it, so a default changed after the question got the document. And Omarchy's own script, run
with stand-ins for everything it starts, opens the agent named without reading the default at all."""

import ast
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest

import helpers
from vitruvian import launch

ENGINE = os.path.join(helpers.ENGINE_ROOT, "python", "vitruvian")
# what looks the default agent up as it runs: never run, whatever is passed to it
LOOKS_UP = ("omarchy-agent-prompt", "omarchy-default-agent")
LAUNCHER = re.compile(r"omarchy[- ]agent(?!s)\b")


def sources():
    for name in sorted(os.listdir(ENGINE)):
        if name.endswith(".py"):
            with open(os.path.join(ENGINE, name), encoding="utf-8") as f:
                yield name, ast.parse(f.read())


def strings(tree):
    """Every string the code holds but its docstrings."""
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(node) is not None:
            docs.add(id(node.body[0].value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            yield node.value


def calls(tree, module, name):
    """Each call of `module.name(…)` in a tree, or of `name(…)` where the module is its own."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr == name and getattr(f.value, "id", "") == module:
            yield node
        elif isinstance(f, ast.Name) and f.id == name:
            yield node


class NoDefaultLauncherTest(unittest.TestCase):
    def test_the_engine_runs_no_launcher_that_looks_the_default_up(self):
        found = [(name, s) for name, tree in sources() for s in strings(tree) if any(w in s for w in LOOKS_UP)]
        self.assertEqual(found, [])

    def test_omarchys_launcher_is_named_in_launch_alone(self):
        found = {name for name, tree in sources() for s in strings(tree) if LAUNCHER.search(s)}
        self.assertEqual(found, {"launch.py"})

    def test_one_function_opens_every_agent_and_names_it(self):
        """Nothing but open_agent builds the launcher's command, and outside launch.py the only other thing started is
        Vitruvian's own engine."""
        builders, starts = [], []
        for name, tree in sources():
            builders += [name for _ in calls(tree, "launch", "agent_command")]
            if name != "launch.py":
                starts += [ast.unparse(c.args[1]) for c in calls(tree, "launch", "start")]
        self.assertEqual(builders, ["launch.py"])
        own = [s for s in starts if s == "argv" or s.startswith("[*launch.engine_argv(), ")]
        self.assertEqual((len(starts), len(own)), (2, 2), starts)

    def test_the_command_always_names_the_agent(self):
        snapshot = getattr(launch, "Snapshot", None)
        self.assertIsNotNone(snapshot, "the launch takes no agent")
        for line, model in (("claude", ""), ("local", "big-30b"), ("/usr/bin/x --y", "")):
            with self.subTest(line=line):
                command = launch.agent_command(snapshot(line, model), "Read it.")
                self.assertEqual(command[:5], ["setsid", "bash", "-lc", 'exec omarchy-agent "$@"', "_"])
                named = ["--agent", line] + (["--local-model", model] if model else [])
                self.assertEqual(command[5:], [*named, "--prompt", "Read it."])

    def test_the_window_and_the_skills_run_none(self):
        """The window opens Omarchy's agents panel to pick one, which opens none; opening one is the engine's alone."""
        found = []
        for root in ("qml", "bin", "agents"):
            for folder, _dirs, names in os.walk(os.path.join(helpers.REPO, root)):
                for name in names:
                    with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
                        text = re.sub(r"^\s*(//|#).*$", "", f.read(), flags=re.M)
                    found += [(name, m) for m in re.findall(r"omarchy-agent[\w-]*|omarchy-default-agent", text)]
        self.assertEqual(found, [])


SCRIPT = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "bin", "omarchy-agent")
# what Omarchy's script runs, each a stand-in that notes its call: the default agent is Codex, every agent is
# installed, and the terminal it would open only says what it was given
STANDS_IN = {
    "omarchy-default-agent": 'echo asked >>"$here/default-asked"\necho codex\n',
    "omarchy-cmd-missing": "exit 1\n",
    "omarchy-agent-cpu-supported": "exit 0\n",
    "omarchy-agent-account-home": "exit 0\n",
    "omarchy-notification-send": "exit 0\n",
    "omarchy-i18n": "exit 0\n",
    "omarchy-models": '[[ $1 == overlay ]] && printf "%s\\n" extension omarchy "$3"\nexit 0\n',
    "omarchy-launch-tui": 'printf "%s\\n" "$@" >"$here/terminal"\n',
}


def named(line, model=""):
    """omarchy-agent's flags for the agent, as a launch passes them; none on an engine that names no agent."""
    if not hasattr(launch, "Snapshot"):
        return []
    return launch._named(launch.Snapshot(line, model))


@unittest.skipUnless(os.path.isfile(SCRIPT), "needs Omarchy's own omarchy-agent")
class OmarchysOwnLauncherTest(unittest.TestCase):
    """What Vitruvian relies on, read from the script Omarchy ships: `--agent` opens the agent named and never asks for
    the default, `--check` opens nothing. Its PATH holds only the stand-ins and three plain tools: no agent is there."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        for name, body in STANDS_IN.items():
            path = os.path.join(self.dir, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"#!/usr/bin/bash\nhere={self.dir}\n{body}")
            os.chmod(path, stat.S_IRWXU)
        for tool in ("grep", "cat", "env"):
            os.symlink(shutil.which(tool), os.path.join(self.dir, tool))

    def run_(self, *args):
        argv = ["/usr/bin/bash", "--noprofile", "--norc", SCRIPT, *args]
        env = {"PATH": self.dir, "HOME": self.dir}
        done = subprocess.run(argv, env=env, cwd=self.dir, capture_output=True, text=True, timeout=60)
        return done.returncode, done.stderr

    def read(self, name):
        try:
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                return f.read().splitlines()
        except OSError:
            return []

    def test_named_it_opens_that_agent_and_never_asks_the_default(self):
        code, said = self.run_(*named("claude"), "--prompt", "Read it.")
        opened = self.read("terminal")
        self.assertEqual((code, self.read("default-asked")), (0, []), said)
        self.assertIn("claude", opened)
        self.assertNotIn("codex", opened)
        self.assertEqual(opened[-1], "Read it.")

    def test_the_local_model_named_opens_in_pi_with_that_model(self):
        code, said = self.run_(*named("local", "host/big"), "--prompt", "Read it.")
        opened = self.read("terminal")
        self.assertEqual((code, self.read("default-asked")), (0, []), said)
        self.assertIn("pi", opened)
        self.assertEqual(opened[-2:], ["--model", "host/big"])

    def test_the_check_opens_nothing(self):
        for line, code in (("claude", 0), ("nosuchagent", 1)):
            with self.subTest(line=line):
                self.assertEqual(self.run_("--agent", line, "--check")[0], code)
                self.assertEqual((self.read("terminal"), self.read("default-asked")), ([], []))


if __name__ == "__main__":
    unittest.main()
