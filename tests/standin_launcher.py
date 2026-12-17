"""Stand-ins for Omarchy's agent launcher (round 74, #17946), so a test can run the very command Vitruvian would and
see which agent it opens, and never open a real one.

A folder holds `omarchy-agent` and `omarchy-agent-prompt`, which answer as Omarchy's own do: --agent opens the agent
named, anything else reads the default agent at that moment, and --check only says whether the agent could be opened.
Opening one only notes it. The command runs with that folder as its whole PATH and no login shell, whose profile could
put Omarchy's own launcher ahead of it: a real agent is never in reach."""

import os
import subprocess
import tempfile
from unittest import mock

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import launch

# bash and its builtins only: nothing else is on the PATH. A flag in `unknown` is one this Omarchy doesn't have yet
LAUNCHER = r"""#!/usr/bin/bash
here=@HERE@
agent= model= prompt= check= named=
unknown() { [[ -e $here/unknown && " $(<"$here/unknown") " == *" $1 "* ]]; }
while (($#)); do
  if unknown "$1"; then echo "Unexpected argument: $1" >&2; exit 1; fi
  case "$1" in
    --agent) named=yes agent=$2; shift 2 ;;
    --local-model) model=$2; shift 2 ;;
    --prompt) prompt=$2; shift 2 ;;
    --check) check=yes; shift ;;
    *) echo "Unexpected argument: $1" >&2; exit 1 ;;
  esac
done
if [[ -z $named ]]; then
  echo asked >>"$here/default-asked"
  read -r agent <"$here/default"
  # a model named opens in Pi whatever the default is, though Omarchy has looked it up
  if [[ $model ]]; then agent=local; fi
fi
if [[ $check ]]; then
  echo "$agent" >>"$here/checks"
  if [[ -e $here/refuses && " $(<"$here/refuses") " == *" $agent "* ]]; then
    echo "Unsupported default agent: $agent" >&2
    exit 1
  fi
  exit 0
fi
printf '%s\0%s\0%s\0' "$agent" "$model" "$prompt" >>"$here/opened"
"""


def opens(agent, model=""):
    """The launch that opens this agent, up to its prompt."""
    named = ["--agent", agent, *(["--local-model", model] if model else [])]
    return ["setsid", "bash", "-lc", 'exec omarchy-agent "$@"', "_", *named, "--prompt"]


def omarchy_opens():
    """For a test of the lookup alone: omarchy-agent says yes to every agent, and the computer's own is never asked."""
    return mock.patch.object(launch, "_omarchy_agent", return_value=(0, ""))


# omarchy-agent-prompt, as Omarchy's own: it names no agent, so the default is looked up as it opens
PROMPT = '#!/usr/bin/bash\nexec @HERE@/omarchy-agent --prompt "$*"\n'
AGENTS = ("claude", "codex")


class Launcher:
    """One computer's launcher: which agents are installed, its default agent, and what was opened."""

    def __init__(self, default="claude", agents=AGENTS):
        self.dir = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self._script("omarchy-agent", LAUNCHER)
        self._script("omarchy-agent-prompt", PROMPT)
        for name in agents:
            self.install(name)
        self.default(default)

    def _script(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace("@HERE@", self.dir))
        os.chmod(path, 0o755)

    def _note(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
            f.write(text + "\n")

    def install(self, name):
        self._script(name, "#!/usr/bin/bash\nexit 1\n")

    def uninstall(self, name):
        os.remove(os.path.join(self.dir, name))

    def default(self, name):
        """Another default agent, as `omarchy default agent` writes it: the file itself, at once."""
        self._note("default", name)

    def refuses(self, *names):
        """Agents this Omarchy doesn't open."""
        self._note("refuses", " ".join(names))

    def without(self, *flags):
        """Flags this Omarchy's omarchy-agent doesn't know."""
        self._note("unknown", " ".join(flags))

    def env(self, **more):
        return {"VITRUVIAN_AGENT_FILE": os.path.join(self.dir, "default"), "VITRUVIAN_AGENT_BIN": self.dir, **more}

    def run(self, command):
        """Runs the command a dry launch printed, as it would have run but for the PATH: ["setsid", "bash", "-lc",
        script, …]. False when there is none to run."""
        if list(command or [])[:3] != ["setsid", "bash", "-lc"]:
            return False
        argv = ["/usr/bin/bash", "--noprofile", "--norc", "-c", *command[3:]]
        subprocess.run(argv, env={"PATH": self.dir, "HOME": self.dir}, cwd=self.dir, check=False, timeout=60)
        return True

    def _read(self, name):
        try:
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""

    def forget(self):
        """What was opened and looked up so far, put away between two cases of one test."""
        for name in ("opened", "default-asked"):
            if os.path.exists(os.path.join(self.dir, name)):
                os.remove(os.path.join(self.dir, name))

    def opened(self):
        """[(agent, model, prompt)] of every agent opened."""
        parts = self._read("opened").split("\0")[:-1]
        return list(zip(parts[::3], parts[1::3], parts[2::3], strict=True))

    def default_asked(self):
        """How many times the launcher looked the default agent up."""
        return len(self._read("default-asked").splitlines())

    def checked(self):
        return self._read("checks").split()
