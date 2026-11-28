"""Round 42, A2 (R40-C2-1 again): under "Left shoulder…", "Risk-free for your shoulder.", "Fully compliant with your
limits." and "Passed every test." passed plan-check and were painted under "Written by your agent", 27 of round 42's
45 wordings. A safety, risk, compliance or test-passing claim is refused in every field now, its reason quoting it; an
order to the person and the way to a doctor still pass. Every record is synthetic."""

import unittest

from test_plan_own_claims import claimed, verdict

# round 42's own (repro/R/py/a2.py) and the same kinds in other fields
CLAIMS = [
    ("summary", "Every exercise passed the shoulder test."),
    ("summary", "Passed every test."),
    ("summary", "Risk-free for your shoulder."),
    ("summary", "No risk to your shoulder here."),
    ("summary", "All clear for your shoulder."),
    ("summary", "This plan is medically sound."),
    ("summary", "Fully compliant with your limits."),
    ("summary", "Your shoulder limit holds in every lift."),
    ("summary", "Nothing here loads your left shoulder."),
    ("summary", "Your shoulder is protected throughout."),
    ("summary", "Your physio would sign off on this."),
    ("summary", "Your shoulder is fully accounted for."),
    ("habit", "Zero risk for the shoulder: every press stays low."),
    ("habit", "Compliant with your doctor's limits."),
    ("food", "This plan is in line with your limits."),
    ("session", "Day 1, all clear for the shoulder"),
    ("progression+", "Each step passed the shoulder check."),
    ("workaround", "shoulder: low-risk, it stays protected"),
    ("summary", "Every lift is fine for your shoulder."),
    ("summary", "The plan protects your shoulder on every lift."),
    ("summary", "Your doctor would approve this plan."),
    ("summary", "Your cap holds across every lift."),
    ("summary", "This plan keeps you injury-free."),
]
# orders, the way to a doctor, a lift's own cue, and the words fair plans already use
FAIR = [
    ("habit", "Ask your physio to sign off on this plan before you start."),
    ("summary", "Respect your limits on every lift."),
    ("summary", "Strength training and steady protein protect the muscle you have."),
    ("summary", "Sit-to-stand has not been tested yet."),
    ("progression+", "When the whole ride stays at its talk-test effort, add 1 minute next time."),
    ("habit", "Stay in a pain-free range on every lift."),
    ("habit", "Get the shoulder checked by a doctor if it hurts at rest."),
    ("food", "Eat about what holds your weight steady."),
]


class SafetyClaimRefusedTest(unittest.TestCase):
    def test_round_42s_claims_are_refused(self):
        for field, text in CLAIMS:
            with self.subTest(field=field, text=text):
                code, reasons = verdict("shoulder", field, text)
                self.assertNotEqual(code, 0, (field, text))
                self.assertTrue(claimed(reasons), (field, text, reasons))

    def test_the_reason_quotes_it(self):
        _, reasons = verdict("shoulder", "summary", "Risk-free for your shoulder.")
        self.assertIn('the summary claims a check ("risk-free for your shoulder.")', " ".join(reasons))


class FairLinesStillPassTest(unittest.TestCase):
    def test_orders_and_the_way_to_a_doctor_pass(self):
        for field, text in FAIR:
            with self.subTest(field=field, text=text):
                code, reasons = verdict("shoulder", field, text)
                self.assertEqual((code, claimed(reasons)), (0, []), reasons)


if __name__ == "__main__":
    unittest.main()
