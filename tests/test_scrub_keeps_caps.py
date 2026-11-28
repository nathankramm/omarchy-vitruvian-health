"""Round 40, M7 (R35-C1-12, R33-M14): the ID scrub took a doctor's cap out of Limits: "Hernia patient: 50 lb limit" was
saved as "Hernia lb limit", "Policy 45 lb max per my surgeon" as "lb max per my surgeon", "Heart patient 130 max heart
rate" as "Heart max heart rate", so the cap reached neither the brief nor the rules. A number with its unit, or a cap's
word, after the label is kept; an ID after it still goes. Every value is synthetic."""

import json
import os
import unittest

from test_coach import HOME_GYM, coach_home, profile_save
from vitruvian import identity, limit_rules

KEPT = [
    ("Hernia patient: 50 lb limit", 50.0),
    ("Policy 45 lb max per my surgeon", 45.0),
    ("PT record: 60 lb max on leg press", 60.0),
    ("Heart patient 130 max heart rate", None),
]
GONE = ["Member ID 4821-A", "MRN 00123456", "Policy 4821-A", "Record: 5512", "patient 55", "Member: 4821", "Member 48"]


class ScrubKeepsCapsTest(unittest.TestCase):
    def test_the_caps_are_saved_whole_and_read(self):
        for text, cap in KEPT:
            with self.subTest(text=text):
                home = coach_home()
                out, code = profile_save(home, {**HOME_GYM, "limits": text})
                self.assertEqual(code, 0, out)
                with open(os.path.join(home, "training-profile.json"), encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["limits"], text)
                if cap is not None:
                    self.assertEqual([lb for lb, _, _ in limit_rules.caps(text)], [cap])

    def test_an_id_after_the_label_still_goes(self):
        for text in GONE:
            with self.subTest(text=text):
                self.assertEqual(identity.numbers_out(text).strip(), "")


if __name__ == "__main__":
    unittest.main()
