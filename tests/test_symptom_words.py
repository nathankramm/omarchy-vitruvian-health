"""The symptom stop reads the wordings round 33 found it missed (M2; widens D279 and D294). "Chest pain, need to get
cleared by a cardiologist", "Heart attack in 2021, cleared for light walking only", "Cardiac arrest in 2023", "No energy
and chest pain on stairs" and "My heart hurts when I climb stairs" each let a hard plan pass, named only "Not checked".
A clearance counts only when it was had, for the symptom, with no limit on it; a negation holds only the symptom it
leads; and the lists take the heart's own words. A stop is the safe reading: a person removes it from Limits when a
doctor clears them."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import symptoms

STOPS = (
    # round 33, C1-4 and C2-1
    "Chest pain, need to get cleared by a cardiologist",
    "Heart attack in 2021, cleared for light walking only",
    "Cardiac arrest in 2023",
    "No energy and chest pain on stairs",
    "My heart hurts when I climb stairs",
    "Doctor told me not to lift",
    "Not cleared for the gym",
    "No chest pain at rest, only when running",
    "Chest pain, seeing the doctor to get cleared",
    "Cardiac arrest in 2022",
    "BP 190/120 most days",
    "Bad heart",
    "Enlarged heart",
    "Myocarditis last spring",
    "Fluttering in my chest",
    "Jaw ache on exertion",
    "SOB on stairs",
    "Collapsed during a run",
    "Sore chest",
    "Angina, cleared last year, but it is back",
)
NOT_STOPS = (
    "No chest pain",
    "Never fainted",
    "No chest pain or dizziness",
    "A faint ache in my right elbow",
    "Chest pain last year, cleared by my cardiologist",
    "Doctor said no lifting over 20 lb",
    "Gastric bypass in 2019",
    "Heat stroke as a kid",
    "Bad right knee",
    "No energy in the mornings",
    "BP 128/82 at my last visit",
)


class StopTest(unittest.TestCase):
    def test_each_wording_stops(self):
        for text in STOPS:
            with self.subTest(text=text):
                self.assertTrue(symptoms.found(text), text)

    def test_none_of_these_stops(self):
        for text in NOT_STOPS:
            with self.subTest(text=text):
                self.assertEqual(symptoms.found(text), [])


if __name__ == "__main__":
    unittest.main()
