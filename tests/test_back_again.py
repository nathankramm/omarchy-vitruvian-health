"""Round 33's C1-4 extras (R33-C1-4x): "Old knee injury; it is back when I run" read the "back" that says again as the
lower back, so every hinge and squat asked for a workaround for a back the person never named. The safe direction, but
a false reading; a "back" after a verb of returning ("is back", "came back", "I'm back to training") is no body part
now, while "back pain", "back surgery", "bad back" and "my back again" still name it. "Sore chest" was already a
symptom only (D308): it stops the plan and names no chest limit. Every value is synthetic."""

import unittest

from test_coach import coach_home, save_profile
from vitruvian import profile


def parts(text):
    return [lim["body_part"] for lim in profile.limit_parts(text)]


class BackAgainTest(unittest.TestCase):
    def test_again_is_no_back(self):
        for text in (
            "My knee pain, it is back",
            "Old knee injury; it’s back when I run",
            "The knee ache came back last week",
            "Right knee clicks; it keeps coming back",
            "I'm back to training after a layoff; left knee is weak",
        ):
            with self.subTest(text=text):
                self.assertEqual(parts(text), ["knee"])

    def test_the_back_is_still_the_back(self):
        for text in (
            "Back pain",
            "I get back pain when I deadlift",
            "Got back surgery in 2024",
            "Bad back",
            "Hurt my back again",
            "Lower back is tight",
        ):
            with self.subTest(text=text):
                self.assertEqual(parts(text), ["lower_back"])

    def test_a_sore_chest_is_a_symptom_and_no_chest(self):
        self.assertEqual(parts("Sore chest"), [])
        self.assertTrue(profile.symptom_stop({"limits": "Sore chest"}))

    def test_the_brief(self):
        b = save_profile(coach_home(), limits="Old knee injury; it is back when I run.")
        self.assertEqual([lim["body_part"] for lim in b["training_profile"]["limit_parts"]], ["knee"])


if __name__ == "__main__":
    unittest.main()
