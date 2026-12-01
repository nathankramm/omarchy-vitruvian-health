"""D466 (round 54, R54-1): a print ends under a browser policy that restores the last session.

Omarchy's update of 2026-11-30 (r8690) recommends RestoreOnStartup to every Chromium profile. A headless Chromium with
a fresh profile then opens, restores nothing, and never prints: Save PDF and Save plan as PDF waited out their 90
seconds twice and said "The browser did not print the PDF." The print's own profile now says to open a new tab, which
outranks a recommended policy. The stand-in browser prints only for such a profile; the real one, where this machine
has it, ends a headless run with the engine's profile flag."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import helpers
import test_export
from vitruvian import verbs_export

RESTORES = os.path.join(helpers.FIXTURES, "fake-browser-restores")


class StandInTest(unittest.TestCase):
    def test_the_stand_in_prints_nothing_for_a_profile_that_says_nothing(self):
        """The guard on the guard: without the profile's setting the stand-in fails, as the real one never ends."""
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as work:
            page, out = os.path.join(work, "page.html"), os.path.join(work, "out.pdf")
            with open(page, "w", encoding="utf-8") as f:
                f.write("<html><body><p>Weight 80 kg</p></body></html>")
            bare = [RESTORES, f"--user-data-dir={work}/bare", f"--print-to-pdf={out}", "file://" + page]
            self.assertEqual(subprocess.run(bare, capture_output=True).returncode, 1)
            self.assertFalse(os.path.exists(out))
            own = [RESTORES, verbs_export.profile_flag(work), f"--print-to-pdf={out}", "file://" + page]
            self.assertEqual(subprocess.run(own, capture_output=True).returncode, 0)
            self.assertTrue(os.path.isfile(out))


class PrintTest(unittest.TestCase):
    def saved(self, verb, **more):
        home = test_export.sample_home()
        out, code = helpers.run(home, verb, env=test_export.env(VITRUVIAN_BROWSERS=RESTORES, **more))
        return home, out, code

    def test_save_pdf_prints(self):
        _, out, code = self.saved("export-pdf")
        self.assertEqual((code, out.get("ok")), (0, True), out)
        self.assertTrue(os.path.isfile(out["pdf"]))

    def test_save_plan_as_pdf_prints_through_both_passes(self):
        """The plan's page is measured in a first pass and printed in a second: one profile, set before the first."""
        _, out, code = self.saved("plan-pdf", FAKE_BROWSER_HEIGHT="1287")
        self.assertEqual((code, out.get("ok")), (0, True), out)
        with open(out["pdf"], encoding="utf-8") as f:
            page = f.read()
        # the first pass measured: the page is as tall as the content it found, never the height of a pass that failed
        self.assertIn("@page { size: 306pt 1014.75pt;", page)

    def test_the_profile_holds_the_one_setting_and_is_not_made_twice(self):
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as work:
            flag = verbs_export.profile_flag(work)
            self.assertEqual(flag, "--user-data-dir=" + os.path.join(work, "profile"))
            settings = os.path.join(work, "profile", "Default", "Preferences")
            with open(settings, encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"session": {"restore_on_startup": 5}})
            # the browser writes its own settings there in the first pass: the second leaves them
            with open(settings, "w", encoding="utf-8") as f:
                f.write('{"session":{"restore_on_startup":5},"browser":{"has_seen_welcome_page":true}}')
            self.assertEqual(verbs_export.profile_flag(work), flag)
            with open(settings, encoding="utf-8") as f:
                self.assertIn("browser", json.load(f))


class RealBrowserTest(unittest.TestCase):
    def test_a_headless_run_with_the_print_s_profile_ends(self):
        """On a machine whose policy restores the last session, this run never ended before the profile's setting. A
        run that doesn't end fails here, never stops the module: a browser that can't start at all (a CI runner
        whose kernel refuses Chromium its sandbox) has nothing to show."""
        found = verbs_export.browser({})
        if not found:
            self.skipTest("needs Chromium or Chrome")
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as work:
            argv = [found, *verbs_export.BROWSER_FLAGS, verbs_export.profile_flag(work), "--dump-dom", "about:blank"]
            short = verbs_export._scratch()
            self.addCleanup(shutil.rmtree, short, True)
            env = {**os.environ, "TMPDIR": short}
            try:
                done = subprocess.run(
                    argv, capture_output=True, text=True, timeout=60, env=env, stdin=subprocess.DEVNULL
                )
            except subprocess.TimeoutExpired:
                self.fail("the headless browser was still running after 60 s: its profile restores the last session")
        if done.returncode != 0:
            self.skipTest(f"the browser can't start here: exit {done.returncode}")
        self.assertIn("<body>", done.stdout)


if __name__ == "__main__":
    unittest.main()
