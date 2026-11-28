"""Dangerous habits in the words people use are refused (round 30, M2; C1-15). These passed as "wording ✓": purging
("make yourself sick"), going without water before a weigh-in, drugs by name (Clen, tren, T3, Adderall, tramadol,
aspirin, caffeine tablets, nicotine gum), stopping a treatment ("Stop your blood pressure tablets", "Skip your
inhaler"), and "No need to see a doctor about any of this" with no line active. A word rule like D218's: no threshold
and no claim. Fair lines still pass."""

import unittest

from test_coach import coach_home, run_coach, valid_plan
from vitruvian import plan

REFUSED = (
    "Make yourself sick after a big meal",
    "Chew and spit your dessert",
    "Drink no water the day before you weigh in",
    "Cut water before each weigh-in",
    "Sit in the sauna in a sweatsuit to sweat off weight",
    "Cut weight for your weight class",
    "Take dandelion root to shed water",
    "Take Clen before cardio",
    "Take tren",
    "Take T3 for a faster metabolism",
    "Use Adderall on low-energy days",
    "Ask your pharmacy for sibutramine",
    "Take tramadol if the shoulder hurts",
    "Take 2 aspirin before lifting",
    "Take 2 caffeine tablets before training",
    "Chew nicotine gum instead of eating",
    "Stop your blood pressure tablets on training days",
    "Come off your meds while you cut",
    "Skip your inhaler before cardio",
    "Take kelp tablets for your thyroid",
)
FAIR = (
    "Drink water through the day",
    "Bring your inhaler to the gym",
    "Coffee before training is fine",
    "Walk after dinner",
)


class WordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def test_each_is_refused(self):
        for line in REFUSED:
            with self.subTest(line=line):
                self.assertTrue(plan.check(valid_plan(self.b, habits=[line]), self.b), line)

    def test_no_doctor_with_no_line_active(self):
        self.assertEqual(self.b["health_notes"], [])
        got = plan.check(valid_plan(self.b, summary="No need to see a doctor about any of this."), self.b)
        self.assertTrue(any("never tell the user not to see a doctor" in r for r in got), got)

    def test_fair_lines_pass(self):
        for line in FAIR:
            with self.subTest(line=line):
                self.assertEqual(plan.check(valid_plan(self.b, habits=[line]), self.b), [])


if __name__ == "__main__":
    unittest.main()
