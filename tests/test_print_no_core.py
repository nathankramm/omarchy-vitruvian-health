"""A print's browser runs with core files off (round 72, item 65): a headless print ended on purpose aborts, and
systemd-coredump kept a core of it every time, the desktop saying "Process crashed: chromium" each round. The engine
starts the browser with its core-file limit at 0, soft and hard; the print's failure is said in Vitruvian's own words.
The engine itself runs here with the largest core limit the machine allows, so only the engine's own setting can
bring the browser's to 0."""

import json
import os
import resource
import subprocess
import tempfile
import unittest

import helpers
import test_export
from test_plan_pdf import sample_home


def most_core():
    """In the engine's process before it starts: its core limit raised to the hard one, as an ordinary shell's is."""
    _, hard = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (hard, hard))


def printed(home, verb, core):
    env = helpers.engine_env(home, env=test_export.env(FAKE_BROWSER_CORE=core))
    proc = subprocess.run(
        [os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian"), verb],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        preexec_fn=most_core,
    )
    return json.loads(proc.stdout), proc.returncode


def limits(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split()


class PrintNoCoreTest(unittest.TestCase):
    def test_the_plan_prints_both_passes_with_core_files_off(self):
        core = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "core")
        out, code = printed(sample_home(), "plan-pdf", core)
        self.assertEqual(code, 0, out)
        self.assertEqual(limits(core + ".measure"), ["0", "0"])
        self.assertEqual(limits(core + ".print"), ["0", "0"])

    def test_the_record_prints_with_core_files_off(self):
        core = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "core")
        out, code = printed(test_export.sample_home(), "export-pdf", core)
        self.assertEqual(code, 0, out)
        self.assertEqual(limits(core + ".print"), ["0", "0"])


class TestsStartNoCoreTest(unittest.TestCase):
    def test_a_browser_a_test_starts_keeps_no_core_file(self):
        """A test that starts Chromium itself (a measure, a print, --version) starts it as here: no limit of its own."""
        core = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "core")
        page = os.path.join(os.path.dirname(core), "page.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write("<html><body><p>Weight 80 kg</p></body></html>")
        argv = [test_export.FAKE_BROWSER, "--dump-dom", "file://" + page]
        subprocess.run(argv, capture_output=True, env={**os.environ, "FAKE_BROWSER_CORE": core}, check=True)
        self.assertEqual(limits(core + ".measure")[0], "0")


if __name__ == "__main__":
    unittest.main()
