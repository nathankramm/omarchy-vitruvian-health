"""A date the brief holds reads as a date (F04, F12, D180). D165's rule stands: a date traces no
number. So the day in a date is never an index number, and no number traces through a date."""

import unittest

import scenarios
from scenarios import d
from test_coach import coach_home, run_coach, valid_plan
from test_plan_brief import add, lab
from vitruvian import plan, units
from vitruvian.plan_text import date_pattern

LAB_DAY = d(12)[:10]
SHORT = units.date_text(LAB_DAY, "us", scenarios.TODAY)
LONG = f"{SHORT}, {LAB_DAY[:4]}"


def brief():
    home = coach_home()
    add(home, [lab("ldl_c", 112, 12)])
    return run_coach(home)[1]


class DateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief()

    def reasons(self, line):
        return plan.check(valid_plan(self.b, summary=f"Lose fat and keep muscle. {line}"), self.b)

    def test_a_lab_with_its_iso_date_is_said_the_window_s_way(self):
        """Round 72 (D551): the brief's own day traces no number, but the window says dates as "Oct 18"."""
        got = self.reasons(f"LDL-C was 112 mg/dL on {LAB_DAY}.")
        self.assertEqual(len(got), 1, got)
        self.assertIn(f'the date {LAB_DAY} in the summary: write it as the window does, "{SHORT}"', got[0])

    def test_a_short_date_passes(self):
        self.assertEqual(self.reasons(f"Your LDL-C from {SHORT} is 112 mg/dL."), [])

    def test_a_date_with_its_year_passes(self):
        self.assertEqual(self.reasons(f"Your LDL-C from {LONG} is 112 mg/dL."), [])

    def test_a_date_the_brief_doesnt_hold_stays_refused(self):
        for day in ("Oct 31", "2026-10-31"):
            self.assertTrue(self.reasons(f"Your LDL-C from {day} is 112 mg/dL."), day)

    def test_a_date_is_still_no_deadline(self):
        got = " ".join(self.reasons(f"Reach your ideal by {SHORT}."))
        self.assertIn("schedule word", got)

    def test_no_number_traces_through_a_date(self):
        """D165: "18 mg/dL" never traces to Oct 18."""
        day = int(LAB_DAY[-2:])
        self.assertTrue(self.reasons(f"Your LDL-C is {day} mg/dL."))

    def test_the_day_alone_is_not_the_date(self):
        day = int(LAB_DAY[-2:])
        self.assertTrue(self.reasons(f"Do {day + 20} squats."))

    def test_a_date_inside_a_word_is_not_cut(self):
        pattern = date_pattern({"date": "2026-10-18"})
        self.assertEqual(pattern.sub(" ", "Oct 180"), "Oct 180")

    def test_case_never_hides_a_date(self):
        self.assertEqual(date_pattern({"date": "2026-10-18"}).sub("", "oct 18"), "")


class WhichDatesTest(unittest.TestCase):
    def days(self, brief_part):
        return date_pattern(brief_part).pattern

    def test_a_date_in_a_sentence_counts(self):
        self.assertIn("2026\\-10\\-07", self.days({"trends": "37.2 in on 2026-10-07"}))

    def test_the_stamp_and_the_old_plan_do_not(self):
        got = date_pattern({"generated_at": "2026-10-18T01:00", "previous_plan": {"date": "2026-10-19"}})
        self.assertEqual(got.sub(" ", "Oct 18 and Oct 19"), "Oct 18 and Oct 19")

    def test_a_history_value_is_not_quotable_by_its_date(self):
        got = date_pattern({"labs": [{"history": [{"value": "120", "date": "2026-07-03"}]}]})
        self.assertEqual(got.sub(" ", "Jul 3"), "Jul 3")

    def test_no_dates_cuts_nothing(self):
        self.assertEqual(date_pattern({}).sub(" ", "Oct 18"), "Oct 18")

    def test_a_month_past_twelve_is_no_date(self):
        self.assertEqual(date_pattern({"date": "2026-13-05"}).sub(" ", "Oct 5"), "Oct 5")


if __name__ == "__main__":
    unittest.main()
