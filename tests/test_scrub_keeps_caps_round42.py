"""Round 42, M7's rest (R35-C1-12): three of round 40's rows still lost the doctor's figure from Limits, and the person
was told "An ID number was left out of Limits.": "As a back patient 135 is my squat ceiling" was saved as "As a back is
my squat ceiling", "Max 45 St. Luke's rehab said" as "Max Luke's rehab said" and "Nothing over 40 Pl" as "Nothing
over". A number said to be the person's ceiling, limit or max, one after a cap's word, and one beside a clinic named
for its saint are figures now; an ID and a street still go. Every value is synthetic."""

import json
import os
import unittest

from test_coach import HOME_GYM, coach_home, profile_save
from vitruvian import profile

KEPT = ["As a back patient 135 is my squat ceiling", "Max 45 St. Luke's rehab said", "Nothing over 40 Pl"]
# an ID after its label and a street in health text still go
GONE = [
    ("Patient 4821 knee", "knee"),
    ("MRN 00123456", ""),
    ("Record 5512", ""),
    ("Lives at 45 Elm St.", "Lives at"),
    ("Knee is bad, 12 Oak Street", "Knee is bad"),
    ("Back sore since the move to 45 St. Mary's Road", "Back sore since the move to"),
]


class ScrubKeepsTheFigureTest(unittest.TestCase):
    def test_round_42s_rows_are_saved_whole(self):
        for text in KEPT:
            with self.subTest(text=text):
                home = coach_home()
                out, code = profile_save(home, {**HOME_GYM, "limits": text})
                self.assertEqual(code, 0, out)
                with open(os.path.join(home, "training-profile.json"), encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["limits"], text)

    def test_an_id_and_a_street_still_go(self):
        for text, left in GONE:
            with self.subTest(text=text):
                self.assertEqual(profile.scrub(text, profile.HEALTH_STREET).strip(), left)


if __name__ == "__main__":
    unittest.main()
