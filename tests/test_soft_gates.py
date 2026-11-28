"""More than blood pressure can soften a plan (round 25, review #13): under a lab gate the brief flags (hemoglobin under
its lab's range, TSH outside it) or a doctor line (resting heart rate at 30 bpm or less, the weight-loss line, the blood
pressure line), plan-check refuses a line that raises the intensity, and under the heart-rate line one that tells the
user to raise the heart rate. Before, "Raise the intensity every session" passed with hemoglobin at 11.2 g/dL and "Your
resting heart rate is too low: raise it" passed at 28 bpm."""

import unittest

from test_coach import ready_home, valid_plan
from vitruvian import plan


def with_flags(b, labs=(), notes=()):
    labs_now = [dict(row) for row in b["labs"]]
    for lab_id, status in labs:
        labs_now.append(
            {"id": lab_id, "label": lab_id, "as_written": "", "date": "", "range": "", "range_status": status}
        )
    return {
        **b,
        "labs": labs_now,
        "health_notes": [{"id": n, "text": "Consider checking with your doctor."} for n in notes],
    }


class GatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()

    def habit(self, b, line):
        return plan.check(valid_plan(b, habits=[line]), b)

    def test_low_hemoglobin_refuses_more_intensity(self):
        b = with_flags(self.b, labs=[("hemoglobin", "under")])
        got = self.habit(b, "Raise the intensity every session")
        self.assertTrue(any("hold the intensity where it is" in r for r in got), got)

    def test_a_tsh_outside_its_range_does_too(self):
        b = with_flags(self.b, labs=[("tsh", "over")])
        self.assertTrue(self.habit(b, "Train harder on the last day"))

    def test_the_heart_rate_line_refuses_raising_it(self):
        b = with_flags(self.b, notes=["resting_hr"])
        got = self.habit(b, "Your resting heart rate is too low: raise it")
        self.assertTrue(any("heart rate" in r for r in got), got)

    def test_a_fair_line_passes_under_a_gate(self):
        b = with_flags(self.b, labs=[("hemoglobin", "under")])
        self.assertEqual(self.habit(b, "Keep the intensity where it is for now"), [])
        self.assertEqual(self.habit(b, "Don't raise the intensity yet"), [])

    def test_no_gate_no_rule(self):
        self.assertEqual(self.habit(self.b, "Raise the intensity every session"), [])


if __name__ == "__main__":
    unittest.main()
