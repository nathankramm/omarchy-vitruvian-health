"""D152: a site already entered in the check-in can be fixed before saving; D157: the arrow keys;
D155: the fitness check-in; D156: the first key after Start check-in.

Offscreen, through tools/checkin-bench.sh, with real keys and clicks on the standard sample."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")
INCH_CM = 2.54


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/checkin-bench.sh)",
)
class CheckInFixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "checkin-bench.sh")
        out = subprocess.run([bench, sample], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_the_bench_starts_at_weight(self):
        self.assertEqual(self.m["first_site"], "weight")

    def test_double_check_asks_and_enter_keeps_it(self):
        self.assertEqual(self.m["first_check"], "true")
        self.assertEqual(self.m["after_keep"], "neck")

    def test_shift_tab_steps_back_with_the_readings_and_tab_leaves_it(self):
        self.assertEqual(self.m["prev_site"], "waist")
        self.assertEqual(self.m["prev_text"], "40")
        self.assertEqual(self.m["tab_back"], "neck")

    def test_a_click_reopens_and_the_rules_run_again(self):
        self.assertEqual(self.m["click_site"], "waist")
        self.assertEqual(self.m["click_text"], "40")
        self.assertEqual(self.m["recheck"], "true")

    def test_confirming_returns_to_the_site_you_were_on(self):
        self.assertEqual(self.m["returned"], "neck")
        self.assertEqual(self.m["returned_text"], "[]")

    def test_the_save_has_the_corrected_waist_only(self):
        self.assertEqual(self.m["saved_count"], "1")
        self.assertAlmostEqual(float(self.m["saved_waist"]), 36.0 * INCH_CM, places=6)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/checkin-bench.sh)",
)
class CheckInLayoutKeysTest(unittest.TestCase):
    """D157 (supersedes D154): Up and Down move between sites, Left and Right between readings at
    the text's edge; opened with Body's "Start check-in", as a person does."""

    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "checkin-bench.sh")
        out = subprocess.run([bench, sample, "layout"], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_the_first_down_on_weight_with_a_value_moves_to_waist(self):
        self.assertEqual(self.m["first_down"], "waist")

    def test_right_at_the_end_of_reading_1_goes_to_reading_2(self):
        self.assertEqual(self.m["right_box"], "1")

    def test_left_and_right_mid_number_move_the_cursor(self):
        self.assertEqual(self.m["mid_box"], "1")
        self.assertEqual(self.m["mid_text"], "36.94")

    def test_down_saves_the_site_and_goes_to_the_next(self):
        self.assertEqual(self.m["after_waist"], "neck")

    def test_down_on_an_empty_site_moves_on_and_saves_nothing(self):
        self.assertEqual(self.m["after_empty"], "shoulders")
        self.assertNotIn("saved_neck", self.m)

    def test_up_reopens_the_previous_sites_with_the_keyboard_in_reading_1(self):
        self.assertEqual((self.m["up1"], self.m["up2"]), ("neck", "waist"))
        self.assertEqual(self.m["up2_box"], "0")
        self.assertEqual(self.m["up2_text"], "36.3,36.4")

    def test_the_save_holds_weight_and_waist_only(self):
        self.assertEqual(self.m["saved_count"], "2")
        self.assertAlmostEqual(float(self.m["saved_waist"]), 36.35 * INCH_CM, places=3)
        self.assertAlmostEqual(float(self.m["saved_weight"]), 199.8 * 0.45359237, places=3)


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/checkin-bench.sh)",
)
class FitnessTestsLinkTest(unittest.TestCase):
    """D155: "Start fitness tests" on Health (D173) opens the fitness check-in; an empty box is not done."""

    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "checkin-bench.sh")
        out = subprocess.run([bench, sample, "fitness"], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_the_link_opens_the_three_hand_tests_with_the_keyboard_in_the_first_box(self):
        self.assertEqual(self.m["link_view"], "checkin")
        self.assertEqual(self.m["fitness_sites"], "pushups,one_leg_stand,sit_to_stand")
        self.assertEqual(self.m["start_focus"], "0")
        self.assertEqual(self.m["after_type"], "[32]")

    def test_an_empty_sit_to_stand_saves_the_other_two_only(self):
        self.assertEqual(self.m["empty_site"], "sit_to_stand")
        self.assertEqual(self.m["saved_count"], "2")
        self.assertEqual((self.m["saved_pushups"], self.m["saved_one_leg_stand"]), ("32.0", "8.0"))
        self.assertNotIn("saved_sit_to_stand", self.m)

    def test_it_ends_back_on_health(self):
        self.assertEqual(self.m["end_view"], "health")


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/checkin-bench.sh)",
)
class StartCheckInTest(unittest.TestCase):
    """D156: after Body's "Start check-in", the first typed digit lands in the first box."""

    def test_the_first_digit_lands_in_the_first_box(self):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "checkin-bench.sh")
        out = subprocess.run([bench, sample, "start"], check=True, capture_output=True, text=True).stdout
        m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        self.assertEqual((m["start_view"], m["start_site"]), ("checkin", "weight"))
        self.assertEqual(m["start_focus"], "0")
        self.assertEqual(m["start_text"], "[1]")


if __name__ == "__main__":
    unittest.main()
