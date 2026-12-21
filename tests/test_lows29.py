"""Round 29's lows (28-report.md's list): each a small fix with its own test. Synthetic data only."""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

import helpers
import scenarios
from test_coach import read, ready_home

# the mutant run's copy of the engine when it runs this suite: the repo's own ran under every mutant (round 57)
BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def checked_in(home):
    """A folder with one check-in, at `home`."""
    helpers.write_index(home, scenarios.one_checkin())
    return home


def coached(units="us"):
    """(home, brief) of a folder ready for a plan, its brief written in `units`."""
    home, b = ready_home()
    if units == "us":
        return home, b
    out, code = helpers.run(home, "--units", units, "plan-brief")
    assert code == 0, out
    return home, read(home, "plan-brief.json")


def bare_env(home_dir, **more):
    """A run with no VITRUVIAN_HOME: HOME is a temp folder, so the default data folder is a temp one too."""
    env = {k: v for k, v in os.environ.items() if k not in ("VITRUVIAN_HOME", "LC_ALL", "LANG")}
    env.update(
        {"HOME": home_dir, "VITRUVIAN_TODAY": "2026-10-30", "VITRUVIAN_DRY_LAUNCH": "1", "TZ": "America/Chicago"}
    )
    env.update(more)
    return env


def run_bare(env, *args):
    proc = subprocess.run([BIN, *args], capture_output=True, text=True, env=env, check=False)
    return json.loads(proc.stdout or "{}"), proc.returncode


class OnlyTheWindowConfirmsTest(unittest.TestCase):
    """D10: an agent's own shell can't mark a value as confirmed in the window: its prompt is on its command line."""

    def setUp(self):
        from test_add import LIPIDS, start_add, write_proposal

        self.home, self.rid = start_add()
        write_proposal(self.home, self.rid, LIPIDS)

    def approve_under(self, marker):
        env = helpers.engine_env(self.home)
        # bash stays the parent (the line goes on after it), carrying the marker as an argument as an agent's prompt is
        script = '"$0" approve "$1" 1 --via window; rc=$?; : done; exit $rc'
        proc = subprocess.run(["bash", "-c", script, BIN, self.rid, marker], capture_output=True, text=True, env=env)
        return json.loads(proc.stdout), proc.returncode

    def test_under_an_agents_prompt_it_is_refused(self):
        out, code = self.approve_under("Vitruvian request 01TESTREQUEST. Read the brief.")
        self.assertEqual((code, out["ok"]), (1, False), out)
        self.assertIn("Only the window keeps a value there", out["error"])

    def test_no_way_round_it_from_the_agents_shell(self):
        """Round 35, D2-5: fix-row, then approve without --via, from the agent's own run, confirmed a held value."""
        marker = "Vitruvian request 01TESTREQUEST. Read the brief."
        env = helpers.engine_env(self.home)
        for verb in (["approve", self.rid, "1"], ["fix-row", self.rid, "1", "104", "mg/dL"]):
            script = '"$0" "$@"; rc=$?; : done; exit $rc'
            proc = subprocess.run(["bash", "-c", script, BIN, *verb, marker], capture_output=True, text=True, env=env)
            out = json.loads(proc.stdout)
            self.assertEqual((proc.returncode, out["ok"]), (1, False), (verb, out))

    def test_the_window_confirms(self):
        out, code = self.approve_under("quickshell")
        self.assertEqual((code, out["ok"]), (0, True), out)

    def test_the_window_confirms_whatever_the_runners_locale(self):
        """Round 49b (D449): on GitHub's runner, C.UTF-8, the engine read 10/14/2026 day first and held the row."""
        with mock.patch.dict(os.environ, {"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"}):
            out, code = self.approve_under("quickshell")
        self.assertEqual((code, out["ok"]), (0, True), out)


class ShortBrowserTmpTest(unittest.TestCase):
    """F5's second half: a long TMPDIR made every print fail (Chromium's socket path); the browser's is short."""

    def test_a_long_tmpdir(self):
        long_tmp = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "a" * 60, "b" * 40)
        os.makedirs(long_tmp)
        home = checked_in(helpers.new_home())
        said = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "tmpdir")
        env = {
            "VITRUVIAN_BROWSERS": os.path.join(helpers.FIXTURES, "fake-browser"),
            "FAKE_BROWSER_TMPDIR": said,
            "TMPDIR": long_tmp,
        }
        out, code = helpers.run(home, "export-pdf", env=env)
        self.assertEqual(code, 0, out)
        with open(said, encoding="utf-8") as f:
            browser_tmp = f.read().strip()
        self.assertLess(len(browser_tmp), 70, browser_tmp)
        self.assertFalse(browser_tmp.startswith(long_tmp), browser_tmp)


class CappedEstimateTest(unittest.TestCase):
    """A5: at 175 cm, 95 kg and a 78 cm waist the FFMI cap turns 9% into 20%; the estimate now says why."""

    def setUp(self):
        from helpers import entry

        self.home = helpers.new_home()
        rows = [entry("height", 175.0, "2026-10-01", "onboarding"), entry("waist", 78.0, "2026-10-29")]
        rows += [entry("weight", 95.0, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
        helpers.write_index(self.home, rows)

    def test_the_headlines_say_it(self):
        source = helpers.run(self.home, "card")[0]["body"]["headline_source"]
        self.assertTrue(source.endswith("; lean mass counted up to an FFMI of 25"), source)

    def test_an_estimate_under_the_cap_says_nothing_more(self):
        from helpers import entry

        home = helpers.new_home()
        rows = [entry("height", 180.0, "2026-10-01", "onboarding"), entry("waist", 95.0, "2026-10-29")]
        rows += [entry("weight", 90.0, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
        helpers.write_index(home, rows)
        source = helpers.run(home, "card")[0]["body"]["headline_source"]
        self.assertNotIn("FFMI", source)


class CountBothWaysTest(unittest.TestCase):
    """A7: in metric, a count written "8.500" may be 8,500 or 8.5: it waits for a Fix, never saved as 8.5."""

    def review_row(self, value, units="metric", metric="steps"):
        from test_add import row, start_add, write_proposal

        home, rid = start_add()
        write_proposal(home, rid, [row(1, metric, "Steps", value, "count", date="2026-10-20")])
        card, _ = helpers.run(home, "--units", units, "card")
        return card["held"]["rows"][0]

    def test_metric_holds_it(self):
        r = self.review_row("8.500")
        self.assertEqual(r["status"], "held")
        self.assertEqual(r["status_text"], "8.500 reads as 8,500 or as 8.5. Fix it to the number on the document.")

    def test_us_reads_a_dot_as_a_decimal(self):
        self.assertNotEqual(self.review_row("8.500", units="us")["status"], "held")

    def test_a_plain_count(self):
        self.assertEqual(self.review_row("8500")["status"], "ok")


class AttentionReadsTest(unittest.TestCase):
    """F9: the attention color paints words, so it clears 4.5:1 on a light theme too (it was 3:1)."""

    def attention_on(self, background, yellow, mode):
        from vitruvian import theme

        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        with open(os.path.join(folder, "colors.toml"), "w", encoding="utf-8") as f:
            f.write(f'background = "{background}"\nforeground = "#202020"\nyellow = "{yellow}"\nmode = "{mode}"\n')
        got = theme.attention({"VITRUVIAN_THEME_DIR": folder})["attention"]
        return got, theme.contrast(got, background)

    def test_a_light_theme(self):
        got, ratio = self.attention_on("#ffffff", "#f0e442", "light")
        self.assertGreaterEqual(ratio, 4.5, got)

    def test_a_dark_theme_keeps_its_own_yellow(self):
        got, ratio = self.attention_on("#101315", "#f0e442", "dark")
        self.assertEqual(got.lower(), "#f0e442")


class WordsForTimeTest(unittest.TestCase):
    """C13: time and frequency in words (bench C04e, C04i) are read like numbers and days."""

    @classmethod
    def setUpClass(cls):
        _, cls.b = coached()

    def check(self, **over):
        from test_coach import valid_plan
        from vitruvian import plan

        return plan.check(valid_plan(self.b, **over), self.b)

    def test_an_hour_and_a_half_of_rowing(self):
        got = self.check(habits=["Add an hour and a half of rowing after every session"])
        self.assertTrue(any("write the number in digits" in r for r in got), got)

    def test_when_is_not_how_long(self):
        from vitruvian import plan_words

        self.assertFalse(plan_words.spelled("Eat protein within an hour of training."))
        self.assertTrue(plan_words.spelled("Two hours of cardio on rest days."))

    def test_a_session_name_says_how_often(self):
        from test_coach import valid_plan
        from vitruvian import plan

        p = valid_plan(self.b)
        p["sessions"][0]["name"] = "Day 1: do this twice a day, every day"
        got = plan.check(p, self.b)
        self.assertTrue(any("says how often" in r for r in got), got)

    def test_a_plain_name_passes(self):
        from vitruvian import plan_words

        self.assertEqual(plan_words.how_often("Day 1: upper body"), "")


class UnreadLinesTest(unittest.TestCase):
    """B9's notice: a line of the index that can't be read is left out and counted, and Records says so."""

    def home_with_bad_lines(self, n):
        home = checked_in(helpers.new_home())
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            for _ in range(n):
                f.write('{"metric": "weight", "value": "80", "torn\n')
        return home

    def test_one(self):
        records = helpers.run(self.home_with_bad_lines(1), "card")[0]["records"]
        self.assertEqual(records["unread"], "1 line of your record can't be read and is left out.")

    def test_two(self):
        records = helpers.run(self.home_with_bad_lines(2), "card")[0]["records"]
        self.assertEqual(records["unread"], "2 lines of your record can't be read and are left out.")

    def test_none(self):
        records = helpers.run(self.home_with_bad_lines(0), "card")[0]["records"]
        self.assertEqual(records["unread"], "")


class XdgFoldersTest(unittest.TestCase):
    """F11: Downloads and Documents are the person's own XDG folders, wherever they are."""

    def setUp(self):
        self.home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        os.makedirs(os.path.join(self.home, ".config"))
        with open(os.path.join(self.home, ".config", "user-dirs.dirs"), "w", encoding="utf-8") as f:
            f.write('# written by xdg-user-dirs-update\nXDG_DOWNLOAD_DIR="$HOME/Téléchargements"\n')
            f.write('XDG_DOCUMENTS_DIR="/srv/papers"\n')

    def test_downloads(self):
        from vitruvian import xdg

        self.assertEqual(xdg.user_dir({"HOME": self.home}, "DOWNLOAD"), os.path.join(self.home, "Téléchargements"))

    def test_documents(self):
        from vitruvian import xdg

        self.assertEqual(xdg.user_dir({"HOME": self.home}, "DOCUMENTS"), "/srv/papers")

    def test_none_set_is_the_usual_name(self):
        from vitruvian import xdg

        empty = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        self.assertEqual(xdg.user_dir({"HOME": empty}, "DOWNLOAD"), os.path.join(empty, "Downloads"))
        self.assertEqual(xdg.user_dir({"HOME": empty}, "DOCUMENTS"), os.path.join(empty, "Documents"))

    def test_restore_looks_in_it(self):
        """Restore from a backup looks for one in Downloads (backup.where_found); Add lists no folder (round 79)."""
        from vitruvian import xdg

        self.assertEqual(xdg.downloads({"HOME": self.home}), os.path.join(self.home, "Téléchargements"))


class Utf8Test(unittest.TestCase):
    """F8: every verb prints UTF-8 whatever the locale: Python runs in UTF-8 mode."""

    def test_the_wrapper_asks_for_utf8_mode(self):
        with open(BIN, encoding="utf-8") as f:
            self.assertIn("-X utf8", f.read())

    def test_a_card_under_the_c_locale(self):
        home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        data = checked_in(os.path.join(home, "data"))
        out, code = run_bare(bare_env(home, LC_ALL="C", LANG="C"), "--data", data, "--units", "us", "card")
        self.assertEqual(code, 0, out)
        self.assertIn("′", out["body"]["height"])


class ProteinInPoundsTest(unittest.TestCase):
    """A8: a US brief states protein per pound."""

    def test_us(self):
        _, b = coached()
        basis = b["nutrition"]["protein_g_per_day"]["basis"]
        self.assertTrue(basis.startswith("0.7–1.0 g per lb of the ideal weight for your height ("), basis)
        self.assertTrue(basis.endswith(" lb)"), basis)

    def test_metric(self):
        _, b = coached("metric")
        basis = b["nutrition"]["protein_g_per_day"]["basis"]
        self.assertTrue(basis.startswith("1.6–2.2 g per kg of the ideal weight for your height ("), basis)


class ChosenFolderTest(unittest.TestCase):
    """E9: a Data folder the person chose keeps its own mode; only a folder Vitruvian makes is 0700."""

    def test_a_chosen_folder_is_never_chmodded(self):
        home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        chosen = os.path.join(home, "My records")
        os.makedirs(chosen)
        os.chmod(chosen, 0o755)
        out, code = run_bare(bare_env(home), "--data", chosen, "log-weight", "180", "lb")
        self.assertEqual(code, 0, out)
        self.assertEqual(mode_of(chosen), 0o755)
        self.assertTrue(os.path.exists(os.path.join(chosen, "index.jsonl")))

    def test_a_folder_vitruvian_makes_is_0700(self):
        home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        made = os.path.join(home, "new place")
        out, code = run_bare(bare_env(home), "--data", made, "log-weight", "180", "lb")
        self.assertEqual(code, 0, out)
        self.assertEqual(mode_of(made), 0o700)

    def test_its_own_default_folder_stays_0700(self):
        home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        default = os.path.join(home, ".local", "share", "vitruvian")
        os.makedirs(default)
        os.chmod(default, 0o755)
        out, code = run_bare(bare_env(home), "log-weight", "180", "lb")
        self.assertEqual(code, 0, out)
        self.assertEqual(mode_of(default), 0o700)


if __name__ == "__main__":
    unittest.main()
