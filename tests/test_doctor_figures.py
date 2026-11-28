"""A doctor's figure in Limits stands (round 33, M1). "Doctor said no more than 60 g of protein a day" refused a plan
naming 60 g and passed one naming 150–205 g; "Doctor said not to lose any more weight" passed only a cut. The brief now
carries the doctor's protein ceiling as the protein figure, and "not to lose weight" holds the weight, so only the plan
that keeps them passes, and each is understood, never "Not checked". Kidney disease or diabetes named there is known
renal or metabolic disease, which preparticipation screening sends to a doctor first, as it does a heart condition
(Riebe et al. 2015; Whitfield et al. 2017; D279's sources): a stop (round 31's Skipped list). Every value is
synthetic."""

import unittest

from test_coach import coach_home, save_profile, valid_plan
from vitruvian import brief, limit_phrases, plan, symptoms

CAP = "Doctor said no more than 60 g of protein a day"
NO_LOSS = "Doctor said not to lose any more weight"


class ProteinCeilingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=CAP)

    def test_the_brief_names_the_doctors_figure(self):
        protein = self.b["nutrition"]["protein_g_per_day"]
        self.assertEqual((protein["low"], protein["high"], protein["text"]), (60, 60, "60 g a day"))
        self.assertEqual(protein["per_meal"], [])

    def test_the_figure_passes_and_more_is_refused(self):
        steady = "Protein 60 g a day; eat about what holds your weight steady."
        food = valid_plan(self.b)["food"]
        self.assertFalse(any("protein" in r.lower() or "60" in r for r in plan.check(valid_plan(self.b), self.b)))
        self.assertTrue(food.startswith("Protein 60 g a day"), food)
        more = plan.check(valid_plan(self.b, food=steady.replace("60 g", "150–205 g")), self.b)
        self.assertTrue(more, more)

    def test_it_is_understood(self):
        self.assertEqual([k for _, k, _ in limit_phrases.classify(CAP)], [limit_phrases.UNDERSTOOD])


class NoWeightLossTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=NO_LOSS)

    def test_the_brief_holds_the_weight(self):
        self.assertEqual((self.b["priority"], self.b["hold"]), ("hold", brief.NO_LOSS_LINE))

    def test_a_cut_is_refused(self):
        got = plan.check(valid_plan(self.b, habits=["Eat less on rest days"]), self.b)
        self.assertTrue(any("no cut" in r for r in got), got)

    def test_it_is_understood(self):
        self.assertEqual([k for _, k, _ in limit_phrases.classify(NO_LOSS)], [limit_phrases.UNDERSTOOD])


class DiseaseTest(unittest.TestCase):
    def test_kidney_disease_or_diabetes_stops(self):
        for text in ("Stage 3 kidney disease", "Type 2 diabetes", "CKD stage 3", "On dialysis", "Diabetic"):
            with self.subTest(text=text):
                self.assertTrue(symptoms.found(text), text)

    def test_a_kidney_or_sugar_word_alone_does_not(self):
        for text in ("Kidney stone last year, all clear now", "No diabetes in the family"):
            with self.subTest(text=text):
                self.assertEqual(symptoms.found(text), [])


if __name__ == "__main__":
    unittest.main()
