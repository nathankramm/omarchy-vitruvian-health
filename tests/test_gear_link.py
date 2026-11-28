""" "Don't have this" shows only over its row or with the keyboard on it, takes no room, and stays reachable with
Tab alone (D186, reversing the always-visible half of D172). Offscreen, with a real pointer and real Tab presses,
through tools/gear-bench.sh, and at the window's narrowest through tools/wrap-bench.sh."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")


def sample():
    folder = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, folder], check=True, capture_output=True)
    return folder


def read(tool, *args):
    out = subprocess.run([os.path.join(helpers.REPO, "tools", tool), *args], check=True, capture_output=True, text=True)
    return dict(line.split("=", 1) for line in out.stdout.splitlines() if "=" in line)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/gear-bench.sh)",
)
class GearLinkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = read("gear-bench.sh", sample())

    def test_at_rest_no_link_paints(self):
        self.assertEqual(self.m["rest_paints_nothing"], "true")

    def test_at_rest_it_keeps_its_name_and_its_place_in_the_tab_order(self):
        self.assertEqual(self.m["rest_in_tab_order"], "true")
        self.assertEqual(self.m["rest_name"], "Don't have this")

    def test_the_pointer_anywhere_on_the_row_shows_it(self):
        self.assertGreater(float(self.m["hover_row_end_opacity"]), 0)
        self.assertGreater(float(self.m["hover_last_line_opacity"]), 0)
        self.assertEqual(self.m["hover_link_opacity"], "1")

    def test_only_that_rows_link_shows(self):
        self.assertEqual(self.m["hover_others_hidden"], "true")
        self.assertEqual(self.m["hover_next_row"], "true")

    def test_it_hides_again_when_the_pointer_leaves(self):
        self.assertEqual(self.m["away_opacity"], "0")

    def test_the_bench_runs_where_a_shift_could_show(self):
        """A line that fits with room to spare can't re-wrap, so it proves nothing."""
        self.assertEqual(self.m["window_width"], "760")
        self.assertGreaterEqual(int(self.m["wrapped_lines"]), 1)

    def test_nothing_shifts(self):
        for key in ("hover_row_end_shifted", "hover_link_shifted", "away_shifted", "tab_shifted"):
            self.assertEqual(self.m[key], "false", key)

    def test_it_takes_the_accent_under_the_pointer_and_on_focus(self):
        self.assertEqual(self.m["hover_link_accent"], "true")
        self.assertEqual(self.m["tab_accent"], "true")

    def test_tab_alone_reaches_it_and_shows_it(self):
        self.assertEqual(self.m["tab_focus"], "0")
        self.assertEqual(self.m["tab_opacity"], "1")

    def test_it_keeps_its_accessible_name_and_role(self):
        self.assertEqual(self.m["tab_name"], "Don't have this")
        self.assertEqual(self.m["tab_role_link"], "true")

    def test_tab_moves_on_and_the_last_link_hides(self):
        self.assertEqual(self.m["tab2_focus"], "1")
        self.assertEqual(self.m["tab2_first_opacity"], "0")
        self.assertGreater(float(self.m["tab2_second_opacity"]), 0)

    def test_shift_tab_goes_back(self):
        self.assertEqual(self.m["backtab_focus"], "0")

    def test_tab_visits_every_link_and_scrolls_each_into_view(self):
        self.assertEqual(self.m["walked"], self.m["links"])
        self.assertEqual(self.m["walked_all_in_view"], "true")

    def test_every_row_that_can_lose_an_item_has_its_link(self):
        """Round 20: with or without a gray line, so Tab reaches each one."""
        self.assertEqual(self.m["links"], self.m["rows_with_link"])

    def test_a_row_with_no_gray_line_shows_it_too(self):
        """Round 20: "Dumbbell curl" says its dumbbells, so its row has no gray line; its link still shows over
        the row, and nothing moves."""
        self.assertGreater(int(self.m["bare_rows_with_link"]), 0)
        self.assertGreater(float(self.m["hover_bare_opacity"]), 0)
        self.assertEqual(self.m["hover_bare_shifted"], "false")

    def test_the_keyboard_can_ask_which_item_and_cancel(self):
        self.assertEqual(self.m["ask_open"], "true")
        self.assertEqual(self.m["ask_link_gone"], "true")
        self.assertEqual(self.m["ask_first_choice_focus"], "true")
        self.assertEqual(self.m["ask_cancel_focus"], "true")
        self.assertEqual(self.m["ask_closed"], "true")
        self.assertEqual(self.m["ask_link_focus_back"], "true")

    def test_space_takes_the_item_out_of_your_setup(self):
        self.assertEqual((self.m["remove_before"], self.m["remove_after"]), ("true", "true"))


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/wrap-bench.sh)",
)
class NarrowWindowTest(unittest.TestCase):
    def test_nothing_splits_at_760_px(self):
        m = read("wrap-bench.sh", "plan", sample())
        self.assertEqual((m["width"], m["split"]), ("760", "0"))


if __name__ == "__main__":
    unittest.main()
