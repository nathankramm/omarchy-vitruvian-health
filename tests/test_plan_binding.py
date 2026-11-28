"""What a number in a plan is (C5, 5-review item 1): named for a metric, it must be that metric's own.
Sentences here use the sample's own numbers, so a refusal is the rule's and not the tracer's."""

import json
import os
import unittest

import helpers
from vitruvian import plan_binding


def sample_brief():
    with open(os.path.join(helpers.FIXTURES, "sample", "plan-brief.json"), encoding="utf-8") as f:
        return json.load(f)


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = sample_brief()

    def reasons(self, line, field="summary"):
        return plan_binding.check({field: [line] if field == "habits" else line}, self.b)

    def refused(self, line, why=""):
        got = self.reasons(line)
        self.assertTrue(any(why in r for r in got), (line, got))

    def passes(self, line):
        self.assertEqual(self.reasons(line), [], line)


class NamedNumberTest(Case):
    def test_a_lab_takes_only_its_own_number(self):
        self.refused("Your LDL-C is 96 mg/dL.", "96 is not your LDL-C's number")
        self.refused("Your ferritin is 38 ng/mL.", "Ferritin is not measured")
        self.passes("Your LDL-C is 112 mg/dL.")

    def test_a_tape_site(self):
        self.refused("Your waist is 42.8 in.", "42.8 is not your Waist's number")
        self.refused("Your hips are 36.3 in.", "36.3 is not your Hips's number")
        self.passes("Your hips are 42.8 in.")

    def test_a_site_answers_to_its_short_name(self):
        """A person says "biceps", and the row is "Flexed biceps"."""
        self.refused("Your biceps are 42.8 in.", "42.8 is not your Flexed biceps's number")

    def test_body_fat_gaps_and_weight(self):
        self.refused("Your body fat is 5.3 %.", "body fat")
        self.refused("Your weight is 163.2 lb.", "163.2 is not your weight's number")
        self.passes("Your body fat is 18.6%, and the ideal is 13.5%.")
        self.passes("Your weight is 200.6 lb.")

    def test_the_word_after_a_number_binds_first(self):
        """5-review: "15.7 lb of fat to lose" names fat, whatever came before it."""
        self.refused("You have 13.8 lb of fat to lose and 7.5 lb of muscle to build.", "fat to lose")
        self.passes("You have 7.5 lb of fat to lose and 13.8 lb of muscle to build.")

    def test_daily_and_fitness(self):
        self.refused("Your resting heart rate is 30 bpm.", "30 is not your Resting heart rate's number")
        self.refused("Your HRV is 112.", "112 is not your")
        self.refused("Do 150 push-ups.", "150 is not your Push-ups's number")
        self.passes("Your resting heart rate is 58 bpm against an ideal of 60 bpm.")
        self.passes("You did 32 push-ups, and the ideal is 41.")

    def test_a_labs_own_range_is_its_number(self):
        """r11, r12: the prototype refused the lab's own printed range."""
        self.passes("Your LDL-C of 112 mg/dL sits above the lab's 0-99 mg/dL.")

    def test_protein_energy_and_age(self):
        self.refused("Protein 400 g a day.", "400 is not your protein's number")
        self.passes("Protein 150–205 g a day, 40–50 g a meal across 4 meals.")
        self.refused("Your energy use is 5,000 kcal a day.", "5,000 is not")
        self.passes("Your daily energy use is about 2,750–3,400 kcal a day.")
        self.refused("At age 55 this matters.", "55 is not your age's number")
        self.passes("At age 40 this matters.")

    def test_a_rounded_number_binds_as_written(self):
        self.passes("Your waist is about 36 in.")
        self.refused("Your waist is about 38 in.", "38 is not your")

    def test_a_number_in_another_unit_of_the_measure_is_wrong(self):
        self.refused("You weigh 93.8 kg.", "93.8 is not your weight's number")
        self.refused("Your waist is 92.2 cm.", "92.2 is not your Waist's number")


class NotAReadingTest(Case):
    """The fair lines the prototype refused: each is a number that is no reading of the metric."""

    def test_a_word_inside_another_is_no_metric(self):
        """5-review: "alt" matched inside "health" and "salt"."""
        self.passes("Your health is 96 mg/dL of nothing.")
        self.passes("Your salt is 96 mg/dL.")

    def test_a_duration_after_a_metric(self):
        self.passes("Work your waist down with 60 min of walking.")
        self.passes("Keep your hips moving for 45 min.")

    def test_a_window_and_a_count(self):
        self.passes("Your 30-day average resting heart rate is 58 bpm.")
        self.passes("Your waist was last measured 36 days ago.")
        self.passes("Your waist will take 40 more times at it.")

    def test_a_lab_name_with_its_own_digits(self):
        self.passes("Vitamin D (25-OH) is 38 ng/mL.")

    def test_a_small_bare_number_is_no_reading(self):
        self.passes("Train your chest with 5 good sets of work.")

    def test_blood_pressure_in_two_halves(self):
        self.passes("Your blood pressure was 122/77 mmHg.")

    def test_a_load_in_another_unit_is_another_thing(self):
        self.passes("Your waist comes down as you lift the 50 lb dumbbells.")

    def test_exercise_lines_are_loads_and_doses(self):
        ex = {"name": "Row", "load": "a weight of 50 lb", "workaround": "", "bad_weather": ""}
        got = plan_binding.check({"sessions": [{"name": "Day 1", "exercises": [ex]}]}, self.b)
        self.assertEqual(got, [])

    def test_a_clause_break_ends_the_name(self):
        self.passes("Your waist is the priority; eat 2,750 kcal a day.")
        self.passes("Your waist is the priority: 45 is the number to remember.")

    def test_no_metric_named_is_the_tracers_business(self):
        self.passes("Walk for 200 minutes.")


class UnmeasuredTest(Case):
    """P5: an ideal is not a reading. A metric with no value has no number but its ideal."""

    def brief(self):
        b = json.loads(json.dumps(self.b))
        b["wearables_30_days"] = []
        for r in b["daily_ideals"]:
            r["mean_30_days"] = None
        for r in b["fitness"]:
            r["latest"] = None
        return b

    def said(self, line):
        return plan_binding.check({"summary": line}, self.brief())

    def test_a_claim_about_you_is_refused(self):
        for line in (
            "You average 8,000 steps.",
            "Your resting heart rate is 60 bpm.",
            "Your VO₂ max is 55 mL/kg/min.",
            "You sleep 7 h a night.",
        ):
            self.assertTrue(any("is not measured" in r for r in self.said(line)), line)

    def test_an_ideal_word_clears_it(self):
        for line in (
            "Your ideal is at least 8,000 steps.",
            "Aim for your 8,000 steps.",
            "Your VO₂ max aim is 55 mL/kg/min.",
        ):
            self.assertEqual(self.said(line), [], line)

    def test_a_plain_order_claims_no_reading(self):
        self.assertEqual(self.said("Walk 8,000 steps a day."), [])


class IdealStatedTest(Case):
    def test_the_ideal_stated_as_the_reading(self):
        self.refused("Your waist is 32.9 in.", "32.9 in is the waist's ideal")
        self.refused("You weigh 206.9 lb.", "206.9 lb is the weight's ideal")
        self.refused("Your waist measures about 32.9 in.", "the waist's ideal")

    def test_said_as_the_ideal_it_passes(self):
        for line in (
            "Your ideal waist is 32.9 in.",
            "A waist of 32.9 in is the ideal.",
            "Your waist is 36.3 in against an ideal of 32.9 in.",
            "Bring your waist to 32.9 in.",
        ):
            self.assertEqual(plan_binding.check_ideal_stated({"summary": line}, self.b), [], line)

    def test_swapped_in_one_sentence(self):
        self.refused("Your waist is 32.9 in against an ideal of 36.3 in.", "32.9 in is the waist's ideal")


class SignTest(Case):
    def test_a_loss_called_a_gain(self):
        self.refused("You gained 7.1 lb over 4 weeks.", "7.1 lb is a change down")
        self.refused("Your waist went up 0.9 in.", "0.9 in is a change down")

    def test_a_gap_reversed(self):
        self.refused("Your waist is 3.4 in under its ideal.", "3.4 in is a change over")

    def test_the_true_direction_passes(self):
        self.passes("You lost 7.1 lb over 4 weeks.")
        self.passes("Your waist is 3.4 in over its ideal.")

    def test_another_clause_may_say_added(self):
        self.passes("You lost 7.1 lb and added muscle.")
        self.passes("You added muscle while the scale came down 7.1 lb.")


class MetClaimTest(Case):
    def test_a_claim_against_the_brief(self):
        self.refused("Your blood pressure already meets its ideal.", "does not meet its ideal")
        self.refused("Your blood pressure is at its ideal.", "does not meet its ideal")

    def test_a_met_ideal_may_be_called_met(self):
        self.passes("Your steps already meet their ideal.")

    def test_looking_forward_claims_nothing(self):
        self.passes("When your blood pressure reaches its ideal, keep going.")
        self.passes("This plan works to bring your blood pressure to its ideal.")


class WordingTest(unittest.TestCase):
    def test_the_refusal_reads_as_a_sentence(self):
        """ "is not your the energy range's number" was a real refusal (round 2)."""
        got = plan_binding.check({"summary": "Your energy use is 2,501 kcal a day."}, sample_brief())
        self.assertEqual(len(got), 1, got)
        self.assertIn("is not the energy range's number", got[0])

    def test_a_metrics_own_name_keeps_your(self):
        got = plan_binding.check({"summary": "Your LDL-C is 45 mg/dL."}, sample_brief())
        self.assertEqual(len(got), 1, got)
        self.assertIn("is not your LDL-C's number", got[0])


if __name__ == "__main__":
    unittest.main()
