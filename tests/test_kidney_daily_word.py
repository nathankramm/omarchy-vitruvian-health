"""Round 54 (R54-3): "40 g three times daily" is 120 g a day, as "three times a day" is (round 30, M4). The kidney
tests asked only for a reason that names the kidney, and since round 37 any second protein figure gives one, so the
word "daily" could go unread. The reason names the day's total. Every value is synthetic."""

import sys
import unittest

from test_coach import valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

TOTALS = (
    ("40 g three times a day.", "120"),
    ("40 g three times daily.", "120"),
    ("40 g twice daily.", "80"),
    ("40 g four times per day.", "160"),
)


class DailyWordTest(unittest.TestCase):
    def test_the_reason_names_the_days_total(self):
        b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        self.assertEqual(b["nutrition"]["protein_g_per_day"]["text"], "75 g a day")
        base = valid_plan(b)["food"]
        for line, total in TOTALS:
            with self.subTest(line=line):
                got = plan.check(valid_plan(b, food=f"{base} {line}"), b)
                self.assertTrue(any(r.endswith(f": {total} is higher") for r in got), got)


if __name__ == "__main__":
    sys.exit(unittest.main())
