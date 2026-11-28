"""A blood-pressure stop lifts on a 7-day average, never on one lower reading, and a reading at or over 160/100 gets
a doctor line (round 29, review #11). Home readings are judged on an average over 7 days, never fewer than 3 (2023 ESH
Guidelines section 4.7; Stergiou et al. 2021), and 160–179 and/or 100–109 mmHg is grade 2 hypertension, which those
guidelines ask to confirm within days or weeks (Mancia et al. 2023; Williams et al. 2018)."""

import unittest

import helpers
from test_bp_stop_holds import TODAY, bp, card, helpers_record, home_with, stop_ids
from test_coach import read, valid_plan
from vitruvian import notes, plan

SOON = "See your doctor soon."


def note_ids(home):
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return [n["id"] for n in read(home, "plan-brief.json")["health_notes"]]


def lines(home):
    return card(home)["health"]["notes"]


class TheStopLiftsOnAWeekTest(unittest.TestCase):
    def test_the_reviews_case_holds(self):
        """Five readings near 190/125, then 175/115: one lower reading never lifts the stop."""
        home = home_with(*(bp(n, 190, 125) for n in range(2, 7)), bp(1, 175, 115))
        self.assertEqual(stop_ids(home), ["blood_pressure"])
        self.assertIn(
            "Blood pressure 190/125 mmHg on Oct 28. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
            lines(home),
        )

    def test_a_week_of_readings_on_three_days_lifts_it(self):
        home = home_with(bp(9, 185, 122), bp(7, 150, 95), bp(4, 148, 94), bp(2, 146, 92))
        self.assertEqual(stop_ids(home), [])

    def test_a_week_on_two_days_holds(self):
        home = home_with(bp(9, 185, 122), bp(8, 150, 95), bp(1, 146, 92))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_three_days_inside_the_week_hold(self):
        home = home_with(bp(6, 185, 122), bp(5, 150, 95), bp(4, 148, 94), bp(0, 146, 92))
        self.assertEqual(stop_ids(home), ["blood_pressure"])

    def test_exactly_a_week_on_lifts_it(self):
        home = home_with(bp(7, 185, 122), bp(6, 150, 95), bp(3, 148, 94), bp(0, 146, 92))
        self.assertEqual(stop_ids(home), [])

    def test_a_reading_over_it_again_starts_the_week_again(self):
        home = home_with(bp(12, 185, 122), bp(10, 150, 95), bp(8, 148, 94), bp(5, 182, 110), bp(3, 140, 90))
        self.assertEqual(stop_ids(home), ["blood_pressure"])
        self.assertEqual(
            notes.bp_stop(helpers_record(home), TODAY, "us"),
            "Blood pressure 182/110 mmHg on Oct 25. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
        )


class TheHighReadingNoteTest(unittest.TestCase):
    def test_178_118_gets_the_line(self):
        home = home_with(bp(2, 178, 118))
        self.assertEqual(stop_ids(home), [])
        self.assertIn(f"Blood pressure 178/118 mmHg on Oct 28. {SOON}", lines(home))
        self.assertIn("high_blood_pressure", note_ids(home))

    def test_the_brief_dates_it_iso(self):
        home = home_with(bp(2, 178, 118))
        helpers.run(home, "plan-brief")
        got = [n["text"] for n in read(home, "plan-brief.json")["health_notes"]]
        self.assertIn(f"Blood pressure 178/118 mmHg on 2026-10-28. {SOON}", got)

    def test_the_plan_tab_shows_it(self):
        home = home_with(bp(2, 178, 118))
        self.assertIn(f"Blood pressure 178/118 mmHg on Oct 28. {SOON}", card(home)["plan"]["health_notes"])

    def test_either_number_at_its_line(self):
        for s, d in ((160, 80), (130, 100)):
            with self.subTest(s=s, d=d):
                self.assertIn(f"Blood pressure {s}/{d} mmHg on Oct 28. {SOON}", lines(home_with(bp(2, s, d))))

    def test_under_both_lines_none(self):
        self.assertFalse([t for t in lines(home_with(bp(2, 159, 99))) if SOON in t])

    def test_one_lower_reading_keeps_it(self):
        home = home_with(bp(3, 165, 102), bp(1, 138, 88))
        self.assertIn(f"Blood pressure 165/102 mmHg on Oct 27. {SOON}", lines(home))

    def test_a_week_on_three_days_lifts_it(self):
        home = home_with(bp(10, 165, 102), bp(8, 138, 88), bp(5, 136, 86), bp(2, 134, 84))
        self.assertFalse([t for t in lines(home) if SOON in t])

    def test_under_a_stop_only_the_stop(self):
        home = home_with(bp(2, 185, 122))
        self.assertFalse([t for t in lines(home) if SOON in t])
        self.assertNotIn("high_blood_pressure", note_ids(home))

    def test_it_holds_the_intensity(self):
        home = home_with(bp(2, 170, 105))
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        got = plan.check(valid_plan(b, habits=["Raise the intensity on your last set."]), b)
        self.assertTrue(any("hold the intensity" in r for r in got), got)

    def test_a_plan_may_not_call_it_fine(self):
        home = home_with(bp(2, 170, 105))
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        got = plan.check(valid_plan(b, habits=["Your blood pressure is fine, so train as usual."]), b)
        self.assertTrue(any("contradicts" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
