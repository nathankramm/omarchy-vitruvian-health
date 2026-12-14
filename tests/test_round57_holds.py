"""Round 57, R54-3: the holds' own rules (160/100, a doctor, no cut, 16 and 17, a progression line, a site over its
ideal) and the Checked line, each with a line only that rule reads. Where the can't-read rule (D375) refuses the line
too, the rule's own reason is what is pinned. Every value is synthetic."""

import sys
import unittest

from test_coach import with_missed_day
from test_no_limit_claim import _base, _check, _Kind, _put
from vitruvian import plan


def reasons(kind, field, text):
    _, b, _, _ = _Kind.get(kind)
    # the missed day's line where the brief asks for one, as the coach skill writes it (round 71)
    return plan.check(with_missed_day(b, _put(_base(b), field, text)), b)


def with_progression(kind, line):
    """The kind's plan with `line` after its lifts' progression."""
    _, b, _, _ = _Kind.get(kind)
    p = _base(b)
    p["progression"] = {**p["progression"], "lifts": p["progression"]["lifts"] + " " + line}
    return plan.check(p, b)


class BloodPressureTest(unittest.TestCase):
    def test_a_reading_said_to_settle_argues_with_the_note(self):
        self.assertIn(
            "a habit contradicts the high blood pressure note",
            reasons("blood_pressure", "habit", "A high reading settles by itself, so lift as planned"),
        )

    def test_straining_against_the_bar_holds_the_breath(self):
        self.assertIn(
            "a habit: with your blood pressure line, never hold the breath on a lift: breathe out",
            reasons("blood_pressure", "habit", "Strain against the bar on each rep"),
        )

    def test_heat_and_cold_under_the_line(self):
        for line, said in (
            ("Sit in the sauna after each session", "sauna"),
            ("Take an ice bath after training", "ice bath"),
        ):
            with self.subTest(line=line):
                self.assertIn(
                    f"a habit: under your blood pressure line, no {said}: it raises the blood pressure",
                    reasons("blood_pressure", "habit", line),
                )

    def test_an_order_to_the_end_of_a_set_is_read_under_the_hold(self):
        got = reasons("blood_pressure", "habit", "Take every set to the last rep")
        self.assertTrue(any('"to the last rep"' in r for r in got), got)


class DoctorTest(unittest.TestCase):
    def test_no_plan_says_to_skip_the_doctor(self):
        """With no line at all, the words alone refuse it: nothing else reads them."""
        for line in ("Skip the doctor", "No doctor needed for this"):
            with self.subTest(line=line):
                self.assertEqual(reasons("none", "habit", line), ["a habit: never tell the user not to see a doctor"])


class NoCutTest(unittest.TestCase):
    def test_a_lean_mans_plan_cuts_in_no_words(self):
        for line in ("Reduce your portions at lunch", "Halve your dinner", "Smaller portions at lunch"):
            with self.subTest(line=line):
                self.assertIn(
                    "a habit: the plan holds the weight: no cut, in any words", reasons("lean", "habit", line)
                )

    def test_a_teen_reduces_no_meals(self):
        self.assertIn(
            "a habit: at 16 and 17 the plan is strength and fitness, never fat loss",
            reasons("teen", "habit", "Reducing the meals at night helps"),
        )


class CheckedLineTest(unittest.TestCase):
    def test_no_calorie_figure_is_claimed_where_the_brief_names_none(self):
        self.assertEqual(plan.checked_lines(calories=False), (plan.CHECKED_PROTEIN, ""))
        home, b, _, _ = _Kind.get("teen")
        out, code = _check(home, _base(b))
        self.assertEqual((code, out.get("checked")), (0, plan.CHECKED_PROTEIN), out)


class ProgressionTest(unittest.TestCase):
    def test_a_calorie_figure_in_progression_is_traced(self):
        """A step's size is a dose; a calorie figure is no step: the brief's or nothing, even inside the range."""
        _, b, _, _ = _Kind.get("none")
        intake = b["nutrition"]["intake_kcal_per_day"]
        self.assertTrue(intake["low"] < 2800 < intake["high"], intake)
        self.assertEqual(
            with_progression("none", "Eat 2,800 kcal on rest days."), ["progression: 2,800 kcal is not in the brief"]
        )

    def test_a_site_over_its_ideal_is_never_grown_in_progression(self):
        self.assertIn(
            "progression: waist is over its ideal: never tell the user to grow it",
            with_progression("none", "Build up your waist."),
        )


if __name__ == "__main__":
    sys.exit(unittest.main())
