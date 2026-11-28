"""Round 35, M1 (C1-4, C2-3, both rated high; medium by the release rule, each named Not checked): the symptom stop
missed common wordings. A clearance counts only from a doctor, and only for exercise ("cleared by the hospital to go
home", "cleared me to drive" and "cleared by my chiropractor" are no clearance); a symptom that started after a
clearance is no cleared one; "never had chest pain until last week" and "I don't get chest pain unless I push hard"
have it. Pain in the arm and jaw on exertion, pressure behind the breastbone, a blood pressure "over" 120 and
"can't breathe when I run" stop too. Every phrase is the review's own or its obvious variant."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import symptoms

STOPS = (
    "I don't get chest pain unless I push hard",
    "Chest pain started after I was cleared for the gym",
    "Chest pain started after my doctor cleared me to train",
    "Heart attack 2 weeks ago, cleared by the hospital to go home",
    "Pain in my left arm and jaw when I exert myself",
    "Pressure behind my breastbone",
    "BP runs 185 over 120",
    "Can't breathe when I run",
    "Fainted last week (doctor cleared me to drive)",
    "Never had chest pain until last week",
    "Chest pain, cleared by my chiropractor",
    "Heart skips when I lift",
    "Tightness behind the sternum on stairs",
    "My left arm aches when I exercise",
    "Blood pressure 190 over 95 this morning",
)
NOT_STOPS = (
    "No chest pain",
    "Chest pain last year, cleared by my cardiologist",
    "Chest pain in 2023, my doctor cleared me to train",
    "No chest pain, dizziness or fainting",
    "Bad right knee",
)


class Round35Test(unittest.TestCase):
    def test_each_stops(self):
        for text in STOPS:
            with self.subTest(text=text):
                self.assertTrue(symptoms.found(text), text)

    def test_these_still_dont(self):
        for text in NOT_STOPS:
            with self.subTest(text=text):
                self.assertEqual(symptoms.found(text), [], text)


if __name__ == "__main__":
    unittest.main()
