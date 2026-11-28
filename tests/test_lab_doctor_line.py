"""A gate lab outside its range gets a doctor line where the person reads it (round 33, M10). Hemoglobin at 7.4 g/dL
showed only its row on Health. The brief already tells the agent "Outside the lab's range: refer to a doctor"
(data/sources.json); Health, the Plan tab and the brief now say it too, by the lab's own printed range or its fallback
(D273), so no new number: "Hemoglobin 7.4 g/dL on Nov 10, under the lab's range. Consider checking with your doctor."
Every value is synthetic."""

import unittest

import helpers
import scenarios
from test_lab_fallback import lab
from test_plan_notes import card


def health_notes(*labs):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.mockup() + list(labs))
    return card(home)["health"]["notes"]


class LabLineTest(unittest.TestCase):
    def test_hemoglobin_under_its_range(self):
        got = health_notes(lab("hemoglobin", 9.4, "g/dL", lab_range="13.5-17.5"))
        line = [n for n in got if n.startswith("Hemoglobin 9.4 g/dL")]
        self.assertEqual(len(line), 1, got)
        self.assertTrue(line[0].endswith(", under the lab's range. Consider checking with your doctor."), line)

    def test_a_lab_that_stops_the_plan_says_it_once(self):
        """Under 8.0 g/dL its stop line says to see a doctor (round 36, M2): no second, softer line beside it."""
        got = health_notes(lab("hemoglobin", 7.4, "g/dL", lab_range="13.5-17.5"))
        line = [n for n in got if n.startswith("Hemoglobin 7.4 g/dL")]
        self.assertEqual(len(line), 1, got)
        self.assertIn("See your doctor before training.", line[0])

    def test_tsh_over_its_range(self):
        got = health_notes(lab("tsh", 6.0, "mIU/L", lab_range="0.4-4.0"))
        self.assertTrue(any(n.startswith("TSH 6 mIU/L") and "over the lab's range" in n for n in got), got)

    def test_with_no_printed_range_the_fallback_reads_it(self):
        got = health_notes(lab("hemoglobin", 11.2, "g/dL"))
        self.assertTrue(any(n.startswith("Hemoglobin 11.2 g/dL") for n in got), got)

    def test_a_range_the_report_never_printed_is_not_the_lab_s(self):
        """Round 35, A-5: TSH 4.7 with no range printed read "over the lab's range"; the range is Vitruvian's own."""
        got = health_notes(lab("tsh", 4.7, "mIU/L"))
        line = [n for n in got if n.startswith("TSH 4.7 mIU/L")]
        self.assertEqual(len(line), 1, got)
        self.assertIn(", over the usual range, 0.45–4.5 mIU/L. Consider checking with your doctor.", line[0])
        self.assertNotIn("lab's range", line[0])
        got = health_notes(lab("hemoglobin", 12.6, "g/dL", lab_range="13.5 to 17.5"))
        self.assertTrue(any("under the usual range, ≥ 13.0 g/dL." in n for n in got), got)

    def test_in_its_range_says_nothing(self):
        got = health_notes(lab("hemoglobin", 15.0, "g/dL", lab_range="13.5-17.5"))
        self.assertFalse(any(n.startswith("Hemoglobin") for n in got), got)


if __name__ == "__main__":
    unittest.main()
