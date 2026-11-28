"""What the tracer reads and what it traces to (C9, C10, S8; 5-review item 2 and Q38)."""

import os
import unittest

import helpers
from test_coach import exercise, one_day, valid_plan
from test_plan_binding import sample_brief
from vitruvian import plan, unit_trace

HAVE = {
    "lb": [50.0, 200.6],
    "kg": [23.0],
    "steps": [8000.0],
    "g": [150.0],
    "h": [7.0],
    "min": [45.0],
    "mmHg": [122.0, 77.0],
}


def forms(text):
    return [(fam, tokens) for _, fam, tokens in unit_trace.found(text)]


class FormsTest(unittest.TestCase):
    def test_a_hyphen_before_a_unit(self):
        self.assertEqual(forms("the 80-lb dumbbells"), [("lb", ["80"])])
        self.assertEqual(forms("a 20-minute walk"), [("min", ["20"])])
        self.assertEqual(forms("10,000-step days"), [("steps", ["10,000"])])
        self.assertEqual(forms("8-hour nights"), [("h", ["8"])])
        self.assertEqual(forms("a 150-gram shake"), [("g", ["150"])])

    def test_a_period_after_a_unit(self):
        for text, family, token in (
            ("300 g/day", "g", "300"),
            ("2 lb/week", "lb", "2"),
            ("8 h/night", "h", "8"),
            ("30 g/meal", "g", "30"),
            ("20 min/session", "min", "20"),
        ):
            self.assertEqual(forms(text), [(family, [token])], text)

    def test_a_slash_of_a_longer_unit_is_that_unit(self):
        self.assertEqual(forms("112 mg/dL")[0][0], unit_trace.family_of("mg/dL"))
        self.assertEqual(forms("1.6 g/kg"), [("g/kg", ["1.6"])])
        self.assertEqual(forms("2 g/lb"), [("g/lb", ["2"])])

    def test_a_unit_in_parentheses(self):
        self.assertEqual(forms("Lose 40 (pounds)"), [("lb", ["40"])])

    def test_the_new_families(self):
        for text, family in (
            ("18 kilos", "kg"),
            ("3 stone", "stone"),
            ("128 oz", "oz"),
            ("500 mg", "mg"),
            ("5000 IU", "IU"),
            ("5 km", "km"),
            ("3 miles", "mile"),
        ):
            self.assertEqual(forms(text), [(family, [text.split()[0]])], text)

    def test_both_halves_of_a_reading(self):
        got = sorted(t for _, fam, tokens in unit_trace.found("122/77 mmHg") if fam == "mmHg" for t in tokens)
        self.assertEqual(got, ["122", "77"])

    def test_the_first_half_is_traced(self):
        self.assertEqual(unit_trace.untraced("122/77 mmHg", HAVE), [])
        self.assertEqual(unit_trace.untraced("180/77 mmHg", HAVE), ["180/77 mmHg"])

    def test_a_ranges_second_end_is_traced_too(self):
        self.assertEqual(unit_trace.untraced("150–999 g", HAVE), ["150–999 g"])
        self.assertEqual(unit_trace.untraced("150 g", HAVE), [])

    def test_a_setups_own_numbers_trace_by_their_keys(self):
        """A setup's weights trace by their key: a metric person's stay in the file in pounds."""
        setup = {"equipment": {"dumbbells": {"weights_lb": [35, 52.5]}}, "minutes_per_session": 45}
        self.assertEqual(unit_trace.brief_units(setup), {"lb": [35.0, 52.5], "min": [45.0]})

    def test_a_ranges_ends_trace_by_their_key(self):
        setup = {"equipment": {"dumbbells": {"range_lb": [5, 50]}}}
        self.assertEqual(unit_trace.brief_units(setup), {"lb": [5.0, 50.0]})

    def test_in_stays_a_word(self):
        self.assertEqual(forms("Rest 3 in a row"), [])
        self.assertEqual(forms("Walk 2 in the morning"), [])

    def test_half_up_as_the_engine_rounds(self):
        """Python's round() takes 0.5 to 0 and 2.5 to 2; the window shows 1 and 3."""
        self.assertTrue(unit_trace.traced("1", "lb", {"lb": [0.5]}))
        self.assertTrue(unit_trace.traced("3", "lb", {"lb": [2.5]}))


class BareTraceTest(unittest.TestCase):
    def test_half_up_as_the_engine_rounds(self):
        self.assertTrue(plan._allowed("13", [12.5]))
        self.assertTrue(plan._allowed("15", [14.5]))


class CheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # these tests trace numbers, not the priority: the sample holds its weight (round 29), so read as a cut it
        # keeps valid_plan's waist plan, and every number stays the sample's
        cls.b = {**sample_brief(), "priority": "waist", "hold": ""}

    def reasons(self, **over):
        return plan.check(valid_plan(self.b, **over), self.b)

    def said(self, habit):
        return self.reasons(habits=[habit])

    def refused(self, habit, why):
        got = self.said(habit)
        self.assertTrue(any(why in r for r in got), (habit, got))

    def test_a_number_in_words_over_twelve(self):
        for line in (
            "Lose forty pounds",
            "Do twenty push-ups",
            "Two hundred grams of protein",
            "Walk a thousand steps",
        ):
            self.refused(line, "write the number in digits")

    def test_twelve_or_less_in_words_passes(self):
        self.assertEqual(self.said("Do twelve bodyweight squats in a row"), [])

    def test_a_k_form(self):
        self.refused("Walk 10k steps", "write the number in digits")
        self.refused("Eat 2k calories", "write the number in digits")

    def test_units_the_brief_never_holds(self):
        for line in ("Lose 3 stone", "Drink 128 oz of water", "Walk 5 km after dinner", "Walk 3 miles after dinner"):
            self.refused(line, "is not in the brief")

    def test_a_rate_with_a_slash(self):
        self.refused("Lose 2 lb/week", "a rate")
        self.refused("Lose 1 %/week", "a weekly rate")

    def test_a_note_is_no_value(self):
        """5-review item 2: "30 bpm" traced through the resting heart rate's note."""
        self.refused("A resting heart rate of 30 bpm", "30 bpm is not in the brief")

    def test_a_note_is_no_bare_number_either(self):
        lab = {"id": "ldl_c", "label": "LDL-C", "as_written": "112 mg/dL", "note": "From 3521 people."}
        b = {**self.b, "labs": [lab]}
        reasons = plan.check(valid_plan(b, habits=["Do 3521 squats"]), b)
        self.assertTrue(any("the number 3521" in r for r in reasons), reasons)

    def test_a_citation_is_no_number(self):
        self.refused("Do 3521 squats", "the number 3521 in a habit is not in the brief")

    def test_a_basis_is_no_value(self):
        self.refused("Your ideal weight is 93.8 kg", "93.8 kg is not in the brief")

    def test_a_previous_plan_is_no_value(self):
        b = {**self.b, "previous_plan": {"summary": "Your LDL-C was 140 mg/dL and 777 steps"}}
        reasons = plan.check(valid_plan(b, habits=["Walk 777 steps"]), b)
        self.assertTrue(any("777 steps is not in the brief" in r for r in reasons), reasons)

    def test_a_bare_number_in_every_field(self):
        """Q38: it reverses D122 and D165's summary-only rule."""
        self.refused("Your LDL-C of 400 is the number to watch", "the number 400 in a habit")
        got = self.reasons(sessions=one_day(exercise(workaround="stop at 777")))
        self.assertTrue(any("the number 777 in exercise" in r for r in got), got)
        food = "Protein 150–205 g a day, 40–50 g a meal across 4 meals; eat a little under your energy use, 777 times."
        self.assertTrue(any("the number 777 in food" in r for r in self.reasons(food=food)))

    def test_twelve_and_under_stay_free(self):
        self.assertEqual(self.said("Do 12 bodyweight squats at a time"), [])

    def test_a_window_is_no_number_to_trace(self):
        self.assertEqual(self.said("Your 45-day average"), [])
        self.assertEqual(self.said("Your 30-day average"), [])

    def test_the_brief_s_own_numbers_pass(self):
        self.assertEqual(self.said("Steps: 8,881 is your average"), [])

    def test_a_number_with_a_unit_is_refused_once(self):
        got = self.said("Lift 777 lb")
        self.assertEqual(len([r for r in got if "777" in r]), 1, got)


class SkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            cls.skill = " ".join(f.read().split())

    def test_the_unit_list_is_the_tracers(self):
        line = self.skill[self.skill.index("plan-check reads") :]
        line = line[: line.index("lab units")]
        for family in unit_trace.FAMILIES:
            name = family[1] if family[0] == "mile" else family[0]
            if name not in ("g/kg", "g/lb", "IU"):
                self.assertIn(name, line, family)

    def test_load_is_only_for_a_stated_weight(self):
        self.assertIn("`load` is only for a stated weight, from `weights_owned`", self.skill)
        self.assertNotIn("a weight you could lift 2 more", self.skill)

    def test_every_number_above_12_in_any_text(self):
        self.assertIn("every number above 12 in any text", self.skill)


if __name__ == "__main__":
    unittest.main()
