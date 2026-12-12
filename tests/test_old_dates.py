"""D185: staleness lives in the display. A value past twice its normal retest interval shows its date
in the attention color, and nothing else changes: no new words, no banners, no bar alert for a lab."""

import os
import re
import shutil
import tempfile
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry
from scenarios import TODAY, d, height_only

FAKE_BROWSER = os.path.join(helpers.FIXTURES, "fake-browser")


def ldl(days_ago):
    e = entry("ldl_c", 112.0, d(days_ago), "document", unit="mg/dL")
    e["orig"] = {"value": "112", "unit": "mg/dL", "label": "LDL"}
    return e


def hdl(days_ago):
    e = entry("hdl_c", 52.0, d(days_ago), "document", unit="mg/dL")
    e["orig"] = {"value": "52", "unit": "mg/dL", "label": "HDL"}
    return e


def body(weight_ago=1, waist_ago=1):
    return [entry("weight", 90.0, d(weight_ago), "quick"), entry("waist", 92.0, d(waist_ago))]


def home_of(rows):
    home = helpers.new_home()
    helpers.write_index(home, height_only() + rows)
    return home


def card_of(rows):
    return helpers.run(home_of(rows), "card")[0]


def by_id(rows):
    return {r["id"]: r for r in rows}


class LabDateTest(unittest.TestCase):
    """Each lab row on its own, after 12 months."""

    def test_a_year_old_lab_is_not_old_a_day_later_it_is(self):
        rows = by_id(card_of(body() + [ldl(365), hdl(366)])["health"]["labs"])
        self.assertIs(rows["ldl_c"]["old"], False)
        self.assertIs(rows["hdl_c"]["old"], True)

    def test_a_new_lab_beside_an_old_one_stays_plain(self):
        rows = by_id(card_of(body() + [ldl(10), hdl(400)])["health"]["labs"])
        self.assertEqual((rows["ldl_c"]["old"], rows["hdl_c"]["old"]), (False, True))


class FitnessDateTest(unittest.TestCase):
    """After 182 days: twice the 91-day retest."""

    def rows(self, days_ago):
        return by_id(card_of(body() + [entry("pushups", 30.0, d(days_ago), unit="count")])["health"]["fitness"])

    def test_at_the_limit_it_is_current(self):
        self.assertIs(self.rows(182)["pushups"]["old"], False)

    def test_past_the_limit_it_is_old(self):
        self.assertIs(self.rows(183)["pushups"]["old"], True)

    def test_a_test_never_taken_has_no_date_to_color(self):
        self.assertIs(self.rows(183)["sit_to_stand"]["old"], False)


class WeightDateTest(unittest.TestCase):
    """After 14 days without a weigh-in. The row has no date until then: its date is what shows."""

    def weight(self, days_ago):
        return card_of(body(weight_ago=days_ago))["body"]["weight"]

    def test_at_the_limit_nothing_shows(self):
        row = self.weight(14)
        self.assertEqual((row["old"], row["note"]), (False, ""))

    def test_past_the_limit_the_date_shows(self):
        row = self.weight(15)
        # D187: the date gets its word
        self.assertEqual((row["old"], row["note"]), (True, "from Oct 15"))

    def test_no_new_words_ride_on_the_date(self):
        self.assertNotRegex(self.weight(40)["note"], r"(?i)old|ago|last|stale|update")


class CheckInDateTest(unittest.TestCase):
    """The line is in the attention color from its due day, so past 28 days its date already is."""

    def test_past_28_days_the_line_with_its_date_is_in_the_attention_color(self):
        status = card_of(body(waist_ago=29))["body"]["tape_status"]
        self.assertTrue(status["due"])
        # D187: past its due day it is overdue, never "Due today"
        self.assertEqual(status["text"], "Last check-in Oct 1 · Overdue since Oct 15")


class LeftAloneTest(unittest.TestCase):
    """Daily rows and a lapsed body fat already say it their own way, and a lab rings no alarm."""

    def test_a_daily_row_has_no_old_date(self):
        row = by_id(card_of(body() + [entry("steps", 9000.0, d(45), unit="count")])["health"]["daily"])["steps"]
        # D514: the row says why it has no average, where it showed "—" (tests/test_daily_no_average.py)
        self.assertEqual(row["mean30"], "No data in 30 days")
        # round 25: only HRV reads as old among the daily rows (tests/test_hrv_old.py)
        self.assertIs(row["old"], False)

    def test_an_old_lab_changes_nothing_but_its_own_row(self):
        fresh, old = card_of(body() + [ldl(10)]), card_of(body() + [ldl(400)])
        for key in ("bar", "quick", "body"):
            self.assertEqual(fresh[key], old[key], key)
        self.assertEqual(fresh["health"]["notes"], old["health"]["notes"])
        self.assertFalse(old["bar"]["attention"])


class OracleTest(unittest.TestCase):
    """The engine against the note's own limits, a day either side of each."""

    def ages(self, kind):
        limit = oracle.OLD_AFTER_DAYS[kind]
        return limit - 1, limit, limit + 1

    def test_a_lab(self):
        for age in self.ages("lab"):
            row = card_of(body() + [ldl(age)])["health"]["labs"][0]
            self.assertEqual(row["old"], oracle.is_old("lab", d(age), TODAY), age)

    def test_a_fitness_test(self):
        for age in self.ages("fitness"):
            rows = card_of(body() + [entry("pushups", 30.0, d(age), unit="count")])["health"]["fitness"]
            self.assertEqual(by_id(rows)["pushups"]["old"], oracle.is_old("fitness", d(age), TODAY), age)

    def test_a_weight(self):
        for age in self.ages("weight"):
            row = card_of(body(weight_ago=age))["body"]["weight"]
            self.assertEqual(row["old"], oracle.is_old("weight", d(age), TODAY), age)

    def test_the_tape_line(self):
        """The line under Make a plan names the waist's day past the same 28 days, and never holds it back (round 63,
        amends D178)."""
        for age in self.ages("tape"):
            coach = card_of(body(waist_ago=age))["plan"]["coach"]
            said = any(n["text"].startswith("Your waist is from ") for n in coach["nudges"])
            self.assertEqual(said, oracle.is_old("tape", d(age), TODAY), (age, coach))
            self.assertEqual((coach["enabled"], coach["reason"]), (True, ""), age)


class OneHomeTest(unittest.TestCase):
    def test_the_limits_live_in_one_module(self):
        limit = re.compile(r"(?:TAPE|FITNESS|LAB|WEIGHT|SCAN)_(?:STALE_)?DAYS\s*=")
        folder = os.path.join(helpers.REPO, "python", "vitruvian")
        found = []
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                if limit.search(f.read()):
                    found.append(name)
        self.assertEqual(found, ["retest.py"])

    def test_the_gate_reads_the_same_28_days(self):
        with open(os.path.join(helpers.REPO, "python", "vitruvian", "verbs_coach.py"), encoding="utf-8") as f:
            self.assertIn("retest.TAPE_DAYS", f.read())


class ExportTest(unittest.TestCase):
    """The same dates in the exports: the attention color in the PDF, bold in the Markdown, which has
    no color, and still no new words."""

    @classmethod
    def setUpClass(cls):
        cls.home = home_of(body() + [ldl(10), hdl(400), entry("pushups", 30.0, d(200), unit="count")])

    def page(self):
        saved = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, saved, True)
        env = {"VITRUVIAN_BROWSERS": FAKE_BROWSER, "VITRUVIAN_EXPORT_DIR": saved}
        out, _ = helpers.run(self.home, "export-pdf", env=env)
        with open(out["pdf"], encoding="utf-8") as f:
            return f.read()

    def markdown(self):
        return helpers.run(self.home, "export-copy")[0]["markdown"]

    def test_the_pdf_colors_the_old_dates_and_only_those(self):
        text = self.page()
        self.assertEqual(len(re.findall(r'<td class="dim old">', text)), 2)
        # a month keeps its day on a line (D459)
        self.assertIn('<td class="dim old"><span class="whole">Sep 25,</span> 2025</td>', text)
        self.assertIn('<td class="dim old"><span class="whole">Apr 13</span></td>', text)
        self.assertIn('<td class="dim"><span class="whole">Oct 20</span></td>', text)

    def test_the_pdfs_palette_holds_the_color(self):
        self.assertRegex(self.page(), r"\.old \{[^}]*color:")

    def test_the_markdown_bolds_the_old_dates_and_only_those(self):
        text = self.markdown()
        self.assertIn("| **Sep 25, 2025** |", text)
        self.assertIn("| **Apr 13** |", text)
        self.assertNotIn("**Oct 20**", text)

    def test_only_the_value_in_use_in_a_labs_history(self):
        """A history is old by nature, so only its newest row, the value in use, takes the mark."""
        home = home_of(body() + [ldl(500), ldl(400)])
        text = helpers.run(home, "export-copy")[0]["markdown"]
        history = text.split("## Lab history", 1)[1]
        self.assertIn("| **Sep 25, 2025** |", history)
        self.assertIn("| Jun 17, 2025 |", history)

    def test_the_newest_check_in_heads_body_history_old_past_28_days(self):
        rows = body(waist_ago=29) + [entry("waist", 93.0, d(43))]
        text = helpers.run(home_of(rows), "export-copy")[0]["markdown"]
        head = text.split("## Body history", 1)[1].strip().splitlines()[0]
        self.assertIn("**Oct 1**", head)
        self.assertIn("Sep 17", head)
        self.assertNotIn("**Sep 17**", head)

    def test_a_check_in_inside_28_days_heads_it_plain(self):
        # Body history keeps a measure with a repeat (round 34, item 6)
        rows = body(waist_ago=28) + [entry("waist", 93.0, d(42))]
        text = helpers.run(home_of(rows), "export-copy")[0]["markdown"]
        self.assertNotIn("**", text.split("## Body history", 1)[1])

    def test_no_new_words_in_either(self):
        for text in (self.page(), self.markdown()):
            self.assertNotRegex(re.sub(r"<style>.*?</style>", "", text, flags=re.S), r"(?i)\bstale\b|out of date")


if __name__ == "__main__":
    unittest.main()
