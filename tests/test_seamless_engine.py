"""D187: the seamless audit's fixes the engine owns: words that say what a control does, which way a gap
goes, and an old value said in words where the screen was wrong or silent."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios

TODAY = "2026-10-30"


def sample(*flags, today=TODAY):
    out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
    subprocess.run([sys.executable, "-B", tool, out, "--today", today, *flags], check=True, capture_output=True)
    return out


class HeldWordsTest(unittest.TestCase):
    """Item 4, on the Records line since round 64 (D497): Keep all is offered once two values can be kept as they read;
    Review's Discard and its question are gone (✗ drops one value, and Remove asks for the whole document)."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample("--review")
        card, _ = helpers.run(cls.home, "card", today=TODAY)
        cls.held = card["held"]

    def test_no_keep_all_while_each_value_needs_a_correction(self):
        # rows 2 and 5 wait for a correction; 1, 3 and 4 saved themselves
        self.assertEqual([r["row"] for r in self.held["rows"]], [2, 5])
        self.assertEqual(self.held["keep_all"], "")

    def test_keep_all_once_two_can_be_kept(self):
        home = sample("--review")
        for row, value, unit in (("2", "2.9", "mmol/L"), ("5", "51", "mg/dL")):
            out, code = helpers.run(home, "fix-row", self.held["id"], row, value, unit, today=TODAY)
            self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card", today=TODAY)
        self.assertEqual(card["held"]["keep_all"], "Keep all")

    def test_discard_and_its_words_are_gone(self):
        for key in ("all_label", "discard_ask", "discard_done"):
            self.assertNotIn(key, self.held)


class GatesSayWhatTheyWaitForTest(unittest.TestCase):
    """Item 7: every dim control says what it waits for, and every gate carries its way forward."""

    def test_the_year_steps_say_what_next_and_save_wait_for(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        card, _ = helpers.run(home, "card", today=TODAY)
        self.assertEqual(card["onboarding"].get("birth_year_waits"), "Next waits for a year from 1900 to 2026.")
        self.assertEqual(card["details"]["labels"].get("year_waits"), "Save waits for a year from 1900 to 2026.")

    def test_your_setup_names_what_save_waits_for(self):
        card, _ = helpers.run(sample(), "card", today=TODAY)
        self.assertEqual(card["plan"]["setup"]["labels"].get("save_waits"), "Save waits for:")

    def test_before_a_weigh_in_the_plan_gate_starts_a_check_in(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        card, _ = helpers.run(home, "card", today=TODAY)
        coach = card["plan"]["coach"]
        self.assertEqual(coach["reason"], "Make a plan waits for a weigh-in and a waist measurement.")
        self.assertEqual((coach["link"], coach["action"]), ("Start check-in \u203a", "checkin"))

    def test_values_to_check_lead_to_records(self):
        """They never hold Make a plan back: the line under it says they aren't in the plan (round 63)."""
        home = sample("--review")
        # the document's read ended: its agent wrote the proposal more than 10 minutes ago
        then = time.time() - 11 * 60
        os.utime(os.path.join(home, "request.json"), (then, then))
        coach = helpers.run(home, "card", today=TODAY)[0]["plan"]["coach"]
        self.assertEqual((coach["enabled"], coach["reason"]), (True, ""))
        nudge = coach["nudges"][-1]
        self.assertRegex(nudge["text"], r"^\d+ values to check aren't in this plan$")
        self.assertEqual((nudge["link"], nudge["action"]), ("Records \u203a", "records"))


class SavedNamesItsFolderTest(unittest.TestCase):
    """Item 10: a saved PDF's notice names the folder it went to, and a click opens that folder."""

    def save(self, verb, home_env=None):
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        env = {"HOME": home_env or tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])}
        env["VITRUVIAN_BROWSERS"] = os.path.join(helpers.FIXTURES, "fake-browser")
        out, code = helpers.run(home, verb, env=env)
        self.assertEqual(code, 0, out)
        return home, out

    def test_the_plan_pdf_names_its_folder(self):
        home, out = self.save("plan-pdf")
        folder = os.path.join(home, "exports")
        self.assertEqual(out.get("folder"), folder)
        self.assertEqual(out.get("text"), f"Saved Vitruvian plan 2026-10-30.pdf in {folder} \u203a")

    def test_the_record_pdf_names_its_folder(self):
        home, out = self.save("export-pdf")
        self.assertEqual(out.get("folder"), os.path.dirname(out["pdf"]))
        self.assertTrue(out.get("text", "").endswith(f" in {out.get('folder')} \u203a"))

    def test_a_folder_in_home_reads_from_the_tilde(self):
        parent = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        home = os.path.join(parent, "sample")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        env = {"HOME": parent, "VITRUVIAN_BROWSERS": os.path.join(helpers.FIXTURES, "fake-browser")}
        out, code = helpers.run(home, "plan-pdf", env=env)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.get("text"), "Saved Vitruvian plan 2026-10-30.pdf in ~/sample/exports \u203a")


class YourDetailsStaysWhereItIsTest(unittest.TestCase):
    """Item 5: Your details is in the bar's right-click menu (D163), and nowhere new (D187)."""

    def test_the_right_click_menu_opens_your_details(self):
        card, _ = helpers.run(sample(), "card", today=TODAY)
        self.assertIn({"id": "details", "label": "Your details"}, card["menu"]["items"])
        with open(os.path.join(helpers.REPO, "qml", "BarWidget.qml"), encoding="utf-8") as f:
            self.assertIn('"details": "details"', f.read())


FAT_NOT_WEIGHT = "Your weight is under its ideal, so the gap is fat against muscle, not weight."


def home_of(entries):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    return home


class GapsSayWhichWayTest(unittest.TestCase):
    """Item 8: "3.3 in over" and "0.8 in under" in place of +3.3 and −0.8, on Body and in the export."""

    @classmethod
    def setUpClass(cls):
        under = {"chest": 0.95, "biceps_flexed": 0.9}
        tape = [
            helpers.entry(site, round(r * scenarios.H74 * under.get(site, 1.08), 2), scenarios.d(3))
            for site, r in oracle.RATIO.items()
        ]
        cls.home = home_of(scenarios.height_only() + scenarios.weights({0: 95.0}) + tape)
        cls.card, _ = helpers.run(cls.home, "card", today=TODAY)
        cls.expected = oracle.expected(cls.home, scenarios.TODAY)

    def test_every_gap_says_over_or_under_by_the_oracle(self):
        rows = {r["id"]: r for r in self.card["body"]["tape"] if r["measured"] and r["gap"] != "at ideal"}
        self.assertIn("chest", rows)
        self.assertIn("waist", rows)
        for sid, row in rows.items():
            way = "over" if self.expected["tape_gap_cm"][sid] > 0 else "under"
            self.assertTrue(row["gap"].endswith(" in " + way), (sid, row["gap"]))
            self.assertNotRegex(row["gap"], "[+\u2212-]")

    def test_the_export_says_it_the_same_way(self):
        markdown = helpers.run(self.home, "export-copy", today=TODAY)[0].get("markdown", "")
        waist = next(line for line in markdown.splitlines() if line.startswith("| Waist"))
        self.assertIn(" in over", waist)
        self.assertNotIn("+", waist)


class FatAgainstMuscleTest(unittest.TestCase):
    """Item 8: a weight under its ideal with fat to lose says the gap is fat against muscle."""

    def note(self, pounds):
        entries = scenarios.height_only() + [
            helpers.entry("weight", pounds * scenarios.LB, scenarios.d(0)),
            helpers.entry("body_fat_pct", 19.0, scenarios.d(10), "document"),
            helpers.entry("waist", 36.0 * scenarios.INCH, scenarios.d(2)),
        ]
        home = home_of(entries)
        card, _ = helpers.run(home, "card", today=TODAY)
        return card["body"].get("headline_note"), oracle.expected(home, scenarios.TODAY)

    def test_under_the_ideal_weight_with_fat_to_lose(self):
        note, x = self.note(200.0)
        self.assertLess(x["weight_kg"], x["weight_ideal_kg"])
        self.assertGreater(x["fat_to_lose_kg"], 0)
        self.assertEqual(note, FAT_NOT_WEIGHT)

    def test_over_the_ideal_weight_says_nothing(self):
        note, x = self.note(214.6)
        self.assertGreater(x["weight_kg"], x["weight_ideal_kg"])
        self.assertEqual(note, "")


class OldDataInWordsTest(unittest.TestCase):
    """Item 9 (narrows D185's color only): a late check-in, a lapsed scan and an old weight say so in words."""

    def card(self, entries):
        return helpers.run(home_of(entries), "card", today=TODAY)[0]

    def tape(self, days_ago):
        return (
            scenarios.height_only() + scenarios.weights({0: 95.0}) + scenarios.full_tape(scenarios.H74, 1.05, days_ago)
        )

    def test_a_late_check_in_is_overdue_since_its_due_day(self):
        card = self.card(self.tape(32))
        # the last tape Sep 28, due 14 days later: Oct 12
        self.assertEqual(card["body"]["tape_status"]["text"], "Last check-in Sep 28 \u00b7 Overdue since Oct 12")
        self.assertIn({"text": "Check-in overdue since Oct 12", "attention": True}, card["quick"]["lines"])

    def test_on_its_due_day_it_is_due_today(self):
        card = self.card(self.tape(14))
        self.assertEqual(card["body"]["tape_status"]["text"], "Last check-in Oct 16 \u00b7 Due today")
        self.assertIn({"text": "Check-in due today", "attention": True}, card["quick"]["lines"])

    def test_late_fitness_tests_are_overdue_too(self):
        tests = [helpers.entry("pushups", 30.0, scenarios.d(100), unit="count")]
        card = self.card(self.tape(3) + tests)
        # done Jul 22, due 91 days later: Oct 21
        self.assertEqual(card["health"]["fitness_status"]["text"], "Overdue since Oct 21")

    def test_a_lapsed_scan_says_why_the_body_fat_is_an_estimate(self):
        card = self.card(scenarios.dexa(29))
        self.assertRegex(
            card["body"]["headline_source"],
            r"^both estimated from your waist on \w{3} \d+ and your weight; "
            r"your Oct 1 measurement is over 28 days old$",
        )

    def test_a_fresh_scan_and_no_scan_read_as_before(self):
        self.assertEqual(self.card(scenarios.dexa(28))["body"]["headline_source"], "both from your Oct 2 measurement")
        self.assertEqual(
            self.card(self.tape(3))["body"]["headline_source"],
            "both estimated from your waist on Oct 27 and your weight",
        )

    def test_an_old_weight_says_from(self):
        entries = scenarios.height_only() + scenarios.weights({20: 95.0}) + scenarios.full_tape(scenarios.H74, 1.05)
        self.assertEqual(self.card(entries)["body"]["weight"]["note"], "from Oct 10")


class DownloadsHeadingTest(unittest.TestCase):
    """Also: Add a document's file list has a heading naming the folder it lists."""

    def test_the_list_is_headed_by_its_folder(self):
        parent = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        home = os.path.join(parent, "vitruvian")
        helpers.write_index(home, scenarios.height_only())
        downloads = os.path.join(parent, "Downloads")
        os.makedirs(downloads)
        out, _ = helpers.run(home, "recent-docs", env={"HOME": parent, "VITRUVIAN_DOWNLOADS": downloads})
        self.assertEqual(out.get("title"), "Recent in ~/Downloads")

    def test_a_folder_outside_home_is_named_whole(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        downloads = os.path.join(helpers.FIXTURES, "downloads")
        out, _ = helpers.run(home, "recent-docs", env={"HOME": "/nonexistent", "VITRUVIAN_DOWNLOADS": downloads})
        self.assertEqual(out.get("title"), "Recent in " + downloads)


class FewerDaysTest(unittest.TestCase):
    """Also: a plan with fewer days than the setup allows says so (plan.py's rule stays: at most)."""

    def plan(self, days):
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
        path = os.path.join(home, "training-profile.json")
        with open(path, encoding="utf-8") as f:
            setup = json.load(f)
        setup["days_per_week"] = days
        with open(path, "w", encoding="utf-8") as f:
            json.dump(setup, f)
        card, _ = helpers.run(home, "card")
        return card["plan"]

    def test_three_days_of_four(self):
        plan = self.plan(4)
        self.assertEqual(len(plan["sessions"]), 3)
        self.assertEqual(plan.get("days_line"), "3 of your 4 days")

    def test_every_day_used_says_nothing(self):
        self.assertEqual(self.plan(3).get("days_line"), "")


class OneLineAtATimeTest(unittest.TestCase):
    """Item 3 beside D175: a failed plan says so in its own line, and "No plan yet" stays away once the wait ends."""

    def test_a_failed_plan_after_stop_waiting_shows_no_second_line(self):
        from test_coach import check, coach_home, run_coach

        home = coach_home()
        run_coach(home)
        out, code = check(home, {"format": 7})
        self.assertEqual(code, 1, out)
        out, code = helpers.run(home, "coach-reset")
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        self.assertIsNotNone(card["plan"]["failed"])
        self.assertFalse(card["waiting"]["coach"])
        self.assertEqual(card["plan"]["text"], "")


class NoFatToLoseTest(unittest.TestCase):
    """Item 8: under the ideal weight with no fat to lose, the line stays away."""

    def test_lean_and_light_says_nothing(self):
        home = home_of(scenarios.build())
        x = oracle.expected(home, scenarios.TODAY)
        self.assertLess(x["weight_kg"], x["weight_ideal_kg"])
        self.assertLessEqual(x["fat_to_lose_kg"], 0)
        card, _ = helpers.run(home, "card", today=TODAY)
        self.assertEqual(card["body"]["headline"][0]["value"], "none")
        self.assertEqual(card["body"].get("headline_note"), "")


if __name__ == "__main__":
    unittest.main()
