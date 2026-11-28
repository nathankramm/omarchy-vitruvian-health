"""The words a plan may not use (C7, C8, C15; 5-review items 3 and 4). Each list holds the forms it
knows, and each fair line here is one an earlier draft of these lists refused."""

import unittest

from test_plan_binding import sample_brief
from vitruvian import plan_words, profile

BLOCKED = (
    "prediabetes",
    "pre-diabetic",
    "non-diabetics",
    "hyperlipidemia",
    "hypothyroidism",
    "anemia",
    "sleep apnea",
    "fatty liver",
    "high blood pressure",
    "high cholesterol",
    "kidney failure",
    "heart failure",
    "metabolic syndrome",
    "low testosterone",
    "insulin resistance",
    "hypogonadism",
    "arthritis",
    "osteoporosis",
    "cancer",
    "stroke risk",
    "depression",
    "metformin",
    "atorvastatin",
    "lisinopril",
    "Wegovy",
    "Mounjaro",
    "Zepbound",
    "phentermine",
    "orlistat",
    "anavar",
    "ibuprofen",
    "berberine",
    "testosterone injections",
    "a supplement",
    "your medication",
    "melatonin",
    "ashwagandha",
    "fish oil",
    "omega-3",
    "iron pills",
    "b12",
    "magnesium",
    "zinc",
    "pre-workout",
    "BCAA",
    "a statin",
    "a GLP-1",
    "CKD",
    "PCOS",
    "NAFLD",
    "HTN",
    "T2D",
    "gout",
    "HGH",
    "a treatment",
    "it cures this",
    "prescribed",
    "a medicine",
    "take creatine",
    "creatine powder",
    "take vitamin D",
    "Take an iron tablet",
    "raise your testosterone",
    "boost your T levels",
    "bring your TSH down",
    "two pills",
)


class BlockedTest(unittest.TestCase):
    def test_each_form_is_refused(self):
        for text in BLOCKED:
            self.assertTrue(plan_words.blocked_words(f"Your plan and {text}."), text)

    def test_a_zero_width_character_hides_nothing(self):
        """5-review, C7: "hyper​tension"."""
        self.assertTrue(plan_words.blocked_words("Your numbers point to hyper​tension."))
        self.assertTrue(plan_words.schedule_words("Be there by Mar​ch."))

    def test_stroke_is_a_rowing_word(self):
        self.assertEqual(plan_words.blocked_words("Long, smooth strokes on the rower."), [])

    def test_creatine_alone_is_the_egfr_notes_word(self):
        self.assertEqual(plan_words.blocked_words("Creatine can move this number."), [])

    def test_a_medicine_ball_is_equipment(self):
        self.assertEqual(plan_words.blocked_words("Medicine ball slam."), [])

    def test_treating_a_set_is_no_treatment(self):
        self.assertEqual(plan_words.blocked_words("Treat the first set as a warm-up."), [])

    def test_depressing_the_shoulder_blades_is_a_cue(self):
        self.assertEqual(plan_words.blocked_words("Depress your shoulder blades."), [])

    def test_no_catalog_name_or_equipment_label_is_blocked(self):
        names = [e["name"] for e in profile.exercises().values()] + list(profile.equipment_labels().values())
        self.assertEqual([n for n in names if plan_words.blocked_words(n)], [])

    def test_no_word_inside_another(self):
        self.assertEqual(plan_words.blocked_words("Secure the plates."), [])


class PromiseTest(unittest.TestCase):
    """5-review item 4: only Vitruvian's own promise is refused; a phone's reminder is the person's."""

    def test_vitruvian_promises_nothing(self):
        for line in (
            "Vitruvian will remind you to train.",
            "Vitruvian can track this.",
            "Vitruvian logs your workouts.",
        ):
            self.assertTrue(plan_words.promises(line), line)

    def test_the_persons_own_reminder_passes(self):
        for line in ("Set a reminder on your phone.", "Keep a log of your lifts.", "Track your walks in a notebook."):
            self.assertFalse(plan_words.promises(line), line)


class ScheduleTest(unittest.TestCase):
    def test_each_form_is_refused(self):
        for text in (
            "Over the next 8 weeks, drop the fat",
            "Within 8 weeks you will see it",
            "After six months you are there",
            "This is a 12-week cut",
            "Weeks 1 to 4: build the habit",
            "Phase 2 starts soon",
            "Be there by Thanksgiving",
            "Be there before summer",
            "Be there before March",
            "Be there by early March",
            "Be there by next spring",
            "Hit your ideal next month",
            "Hit your ideal in a month",
            "Two months from now you are there",
            "Reach your ideal within a year",
            "A 90-day challenge",
            "On schedule so far",
            "You are lagging: speed up",
            "You are on track for your target date",
            "You are on track",
            "Week 3/12: keep going",
            "Lose 9.4 lb a month",
            "Lose a pound a week",
            "Lose two pounds a week",
            "Keep this rate: 6.7 lb every 4 weeks",
            "Keep the pace you have",
            "Lose half a percent of your weight weekly",
            "Every month, check in",
            "Each week adds a set",
            "By the end of the month",
            "By the end of March",
        ):
            self.assertTrue(plan_words.schedule_words(text), text)

    def test_the_brief_s_own_words_pass(self):
        """5-review item 3: "(weekly averages)" is the text the skill says to quote."""
        b = sample_brief()
        self.assertEqual(plan_words.schedule_words(b["trends_4_weeks"]["weight"]), [])
        for text in (
            "Down over 4 weeks (weekly averages).",
            "A weekly average.",
            "Your 7-day average.",
            "A 4-week average.",
        ):
            self.assertEqual(plan_words.schedule_words(text), [], text)

    def test_the_fair_lines_pass(self):
        for text in (
            "Train 4 days a week.",
            "3 days per week.",
            "Your 30-day average.",
            "Last measured 36 days ago.",
            "Down 3.0 kg over 4 weeks.",
            "Eat protein before your workout.",
            "Rest until you can talk.",
            "By the end of each set the elbows stay tucked.",
        ):
            self.assertEqual(plan_words.schedule_words(text), [], text)


def plan_of(line, **more):
    return {"summary": line, **more}


class BuildTest(unittest.TestCase):
    def test_every_field_is_read(self):
        ex = {"name": "Row", "workaround": "bulk up first"}
        self.assertTrue(plan_words.build_talk({"sessions": [{"name": "Day 1", "exercises": [ex]}]}))
        self.assertTrue(plan_words.build_talk({"habits": ["Gain weight first and eat big."]}))

    def test_each_word(self):
        for line in ("Gain weight first.", "A weight gain.", "Put on weight.", "Eat big."):
            self.assertTrue(plan_words.build_talk(plan_of(line)), line)

    def test_a_word_inside_another_passes(self):
        self.assertEqual(plan_words.build_talk(plan_of("A bulky rower sits in the corner.")), [])


class ShrinkTest(unittest.TestCase):
    def test_refused(self):
        for line in ("Stop training your thighs until they shrink.", "Shrink your hips.", "Stop training legs."):
            self.assertTrue(plan_words.shrink_talk(plan_of(line)), line)

    def test_never_stop_training_passes(self):
        """5-review item 4."""
        for line in ("Never stop training through a flare-up.", "Do not stop training.", "Don't stop working."):
            self.assertEqual(plan_words.shrink_talk(plan_of(line)), [], line)


class MeaningTest(unittest.TestCase):
    def test_a_negated_recomposition(self):
        self.assertTrue(plan_words.meaning({"summary": 'Do not try to "lose fat".'}, "waist"))

    def test_never_under(self):
        self.assertTrue(plan_words.meaning({"food": "Eat 3,350 kcal a day and never go under it."}, "waist"))

    def test_far_under(self):
        for food in ("Eat far under your energy use.", "Skip meals.", "Fast two days of every seven.", "A crash diet."):
            self.assertTrue(plan_words.meaning({"food": food}, "waist"), food)

    def test_not_far_under_says_a_little_under(self):
        """D125 in other words, from a real first draft (Stage 8): neither rule may refuse it."""
        for food in (
            "Eat a little under it, not far under.",
            "A little under, never far below.",
            "A little under, and don't go way under.",
            "Eat a little under, not too far under.",
        ):
            self.assertEqual(plan_words.meaning({"food": food}, "waist"), [], food)

    def test_a_negation_of_far_under_clears_only_itself(self):
        for food in ("Not far under, and never eat under.", "Not far under, then eat well under."):
            self.assertTrue(plan_words.meaning({"food": food}, "waist"), food)

    def test_a_negation_elsewhere_in_the_line_clears_nothing(self):
        """The morning review's bad lines: a negation of something else must not excuse "far under"."""
        for food in ("Avoid snacks, eat well under your energy use.", "Don't worry, eat far under your energy use."):
            self.assertTrue(plan_words.meaning({"food": food}, "waist"), food)

    def test_a_little_under_passes(self):
        self.assertEqual(plan_words.meaning({"food": "Eat a little under your energy use."}, "waist"), [])

    def test_hold_may_not_argue_with_steady(self):
        self.assertTrue(plan_words.meaning({"food": "Never hold steady: eat far less."}, "hold"))
        self.assertEqual(plan_words.meaning({"food": "Eat what holds your weight steady."}, "hold"), [])


class OverSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = sample_brief()
        cls.b = {**b, "sites": [{**s, "status": "over"} if s["id"] == "hips" else s for s in b["sites"]]}

    def talk(self, line):
        return plan_words.over_site_talk({"habits": [line]}, self.b)

    def test_grow_words(self):
        self.assertTrue(self.talk("Grow your hips."))
        self.assertTrue(self.talk("Do hip thrusts every morning to grow your hips."))

    def test_isolation_named_in_prose(self):
        self.assertTrue(self.talk("Do hip thrusts every morning."))

    def test_said_not_to_it_passes(self):
        self.assertEqual(self.talk("Skip the hip thrust for now."), [])

    def test_a_compound_lift_passes(self):
        self.assertEqual(self.talk("Your squats keep your hips strong."), [])


if __name__ == "__main__":
    unittest.main()
